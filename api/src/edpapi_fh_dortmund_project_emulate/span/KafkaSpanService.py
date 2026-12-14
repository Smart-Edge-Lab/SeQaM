import asyncio
import json
import logging
import os
import time
from typing import List, Any, Sequence

from confluent_kafka import Producer, Consumer, KafkaError  # type: ignore
from confluent_kafka.admin import AdminClient, NewTopic  # type: ignore
from edpapi_fh_dortmund_project_emulate.common.DbService import DbService
from seqam_data_fh_dortmund_project_emulate.span import SpanStatistics, Span
from edpapi_fh_dortmund_project_emulate.span.SpanService import SpanService
from seqam_component_vocabulary_fh_dortmund_project_emulate.utils import BackgroundAsyncWorker

logger = logging.getLogger(__name__)


class KafkaSpanService(SpanService, BackgroundAsyncWorker):
    def __init__(self, db_service: DbService, bootstrap_servers: str | None = None, topic: str = "spans") -> None:
        self.db_service = db_service
        if bootstrap_servers is None:
            bootstrap_servers = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
        self.bootstrap_servers = bootstrap_servers
        self.topic = topic
        self.producer = None
        self.table_name = "seqam_fh_dortmund_project_emulate.spans"
        self._consumer_conf = {
            "bootstrap.servers": self.bootstrap_servers,
            "group.id": "edpapi-span-consumer",
            "auto.offset.reset": "earliest",
            "enable.auto.commit": True
        }
        self._running = False

    def _get_producer(self) -> Producer:
        if self.producer is None:
            print(f"DEBUG: Creating Kafka Producer for process {os.getpid()}")
            self.producer = Producer({"bootstrap.servers": self.bootstrap_servers})
        return self.producer

    def save_span(self, span: Span) -> None:
        def delivery_report(err: Any, msg: Any) -> None:
            if err is not None:
                print(f"DEBUG: Kafka delivery failed: {err}")
            else:
                print(f"DEBUG: Kafka message delivered to {msg.topic()} [{msg.partition()}]")

        print(f"DEBUG: save_span started for span {span.span_id} in process {os.getpid()}")
        start_time = time.time()
        try:
            producer = self._get_producer()
            producer.produce(
                self.topic,
                key=span.trace_id.encode('utf-8'),
                value=span.json().encode("utf-8"),
                callback=delivery_report
            )
            # Poll to trigger delivery report callbacks
            producer.poll(0)
            
            produce_time = time.time()
            print(f"DEBUG: Kafka produce call took {produce_time - start_time:.4f}s")
            
            # Use a timeout to avoid hanging forever
            unflushed = producer.flush(timeout=5.0)
            flush_time = time.time()
            print(f"DEBUG: Kafka flush took {flush_time - produce_time:.4f}s, unflushed: {unflushed}")
            
            if unflushed > 0:
                print("DEBUG: Kafka flush timed out!")
                
            logger.info(f"Span saved to Kafka in {flush_time - start_time:.4f}s")
        except Exception as e:
            print(f"DEBUG: Exception in save_span: {e}")
            logger.error(f"Exception in save_span: {e}")

    async def setup(self) -> None:
        if self._running:
            return
        await self._ensure_topic_exists()
        self._running = True
        self._run_in_background(self._consume_loop())

    async def _ensure_topic_exists(self) -> None:
        admin_client = AdminClient({"bootstrap.servers": self.bootstrap_servers})
        try:
            metadata = await asyncio.to_thread(admin_client.list_topics, timeout=10)
            if self.topic not in metadata.topics:
                logger.info(f"Topic {self.topic} not found, creating it...")
                new_topic = NewTopic(self.topic, num_partitions=1, replication_factor=1)
                futures = admin_client.create_topics([new_topic])
                for topic, future in futures.items():
                    try:
                        await asyncio.to_thread(future.result)
                        logger.info(f"Topic {topic} created successfully")
                    except Exception as e:
                        logger.error(f"Failed to create topic {topic}: {e}")
            else:
                logger.debug(f"Topic {self.topic} already exists")
        except Exception as e:
            logger.error(f"Error checking/creating Kafka topic: {e}")

    async def _consume_loop(self) -> None:
        consumer = Consumer(self._consumer_conf)
        consumer.subscribe([self.topic])
        logger.info(f"Started Kafka consumer for topic {self.topic}")
        try:
            while self._running:
                msg = await asyncio.to_thread(consumer.poll, 1.0)
                if msg is None:
                    continue
                if msg.error():
                    if msg.error().code() == KafkaError._PARTITION_EOF:
                        continue
                    else:
                        logger.error(f"Kafka consumer error: {msg.error()}")
                        # Wait a bit before retrying
                        await asyncio.sleep(5)
                        continue
                
                try:
                    span = Span.parse_raw(msg.value())
                    logger.debug(f"Received span {span.span_id} from Kafka, inserting to DB")
                    self._insert_into_db(span)
                    logger.debug(f"Span {span.span_id} inserted to DB")
                except Exception as e:
                    logger.error(f"Failed to process span message: {e}")
        finally:
            consumer.close()
            self._running = False

    def _insert_into_db(self, span: Span) -> None:
        start_time = time.time()
        tags = {str(k): str(v) for k, v in span.tags.items()} if span.tags else {}
        self.db_service.ainsert(
            self.table_name,
            [[
                span.app_name,
                span.trace_id,
                span.parent_span_id,
                span.span_id,
                span.name,
                span.timestamp,
                span.duration,
                tags
            ]],
            ["app_name", "trace_id", "parent_span_id", "span_id", "name", "timestamp", "duration", "tags"]
        )
        logger.info(f"Span {span.span_id} inserted into ClickHouse in {time.time() - start_time:.4f}s")

    def get_spans(
        self,
        app_name: str,
        span_name: str,
        limit: int | None = None,
        start_time: int | None = None,
        duration: int | None = None,
    ) -> List[Span]:
        sql = f"SELECT * FROM {self.table_name} WHERE app_name = %(app_name)s AND name = %(span_name)s"
        params: dict[str, Any] = {"app_name": app_name, "span_name": span_name}
        
        if start_time:
            sql += " AND timestamp >= %(start_time)s"
            params["start_time"] = start_time
        if start_time and duration:
            sql += " AND timestamp <= %(end_time)s"
            params["end_time"] = start_time + duration
            
        sql += " ORDER BY timestamp DESC"
        if limit:
            sql += f" LIMIT {limit}"
        
        r = self.db_service.query(sql, params)
        if r and r.result_rows:
            return [self._row_to_span(row) for row in r.result_rows]
        return []

    def _row_to_span(self, row: Sequence[Any]) -> Span:
        # Columns: app_name, trace_id, parent_span_id, span_id, name, timestamp, duration, tags
        return Span(
            app_name=row[0],
            trace_id=row[1],
            parent_span_id=row[2],
            span_id=row[3],
            name=row[4],
            timestamp=row[5],
            duration=row[6],
            tags=row[7]
        )

    def get_span_names(
        self,
        app_name: str,
        limit: int | None = None,
        start_time: int | None = None,
        duration: int | None = None,
    ) -> list[str]:
        sql = f"SELECT DISTINCT name FROM {self.table_name} WHERE app_name = %(app_name)s"
        params: dict[str, Any] = {"app_name": app_name}
        
        if start_time:
            sql += " AND timestamp >= %(start_time)s"
            params["start_time"] = start_time
        if start_time and duration:
            sql += " AND timestamp <= %(end_time)s"
            params["end_time"] = start_time + duration
            
        if limit:
            sql += f" LIMIT {limit}"
            
        return self.db_service.get_str_list(sql, params)

    def get_child_spans(
        self,
        app_name: str,
        trace_id: str,
        span_id: str,
    ) -> list[Span]:
        sql = f"SELECT * FROM {self.table_name} WHERE app_name = %(app_name)s AND trace_id = %(trace_id)s AND parent_span_id = %(span_id)s"
        params = {"app_name": app_name, "trace_id": trace_id, "span_id": span_id}
        r = self.db_service.query(sql, params)
        if r and r.result_rows:
            return [self._row_to_span(row) for row in r.result_rows]
        return []

    def get_span_statistics(
        self,
        app_name: str,
        start_time: int | None = None,
        duration: int | None = None,
        extra_statistics: bool = False,
        raw_data: bool = False,
        nanos: bool = False,
    ) -> list[SpanStatistics]:
        sql = f"""
            SELECT 
                name, 
                min(duration), 
                avg(duration), 
                max(duration), 
                count() 
            FROM {self.table_name} 
            WHERE app_name = %(app_name)s
        """
        params: dict[str, Any] = {"app_name": app_name}
        
        if start_time:
            sql += " AND timestamp >= %(start_time)s"
            params["start_time"] = start_time
        if start_time and duration:
            sql += " AND timestamp <= %(end_time)s"
            params["end_time"] = start_time + duration
            
        sql += " GROUP BY name"
        
        r = self.db_service.query(sql, params)
        result = []
        if r and r.result_rows:
            for row in r.result_rows:
                ss = SpanStatistics(
                    name=row[0],
                    min_duration=row[1],
                    avg_duration=row[2],
                    max_duration=row[3],
                    count=row[4]
                )
                if raw_data:
                    ss.raw_data = self.get_spans(app_name, row[0], start_time=start_time, duration=duration)
                result.append(ss)
        return result
