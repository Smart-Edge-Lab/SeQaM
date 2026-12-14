
import unittest
from unittest.mock import MagicMock

from pydantic import BaseModel

from edpapi_fh_dortmund_project_emulate.cache.cache_service import CacheServiceInDb
from tests.db_service_mock import DbServiceMockTest


class MyModel(BaseModel):
    foo: str


class TestCacheServiceInDb(DbServiceMockTest):

    def setUp(self) -> None:
        super().setUp()
        self.db_service_mock.query = MagicMock()
        self.db_service_mock.insert = MagicMock()
        self.cache = CacheServiceInDb(
            prefix='test',
            model_class=MyModel,
            db_service=self.db_service_mock,
            ttl=60,
        )

    async def test_get_pydantic(self) -> None:
        # Arrange
        self.db_service_mock.query.return_value.result_rows = [['{"foo": "bar"}']]

        # Act
        result = await self.cache.get_pydantic('some_key')

        # Assert
        self.assertEqual(result, MyModel(foo='bar'))
        self.db_service_mock.query.assert_called_once_with(
            "SELECT value FROM seqam_fh_dortmund_project_emulate.cache WHERE prefix = %(prefix)s AND key = %(key)s",
            {'prefix': 'test', 'key': 'some_key'}
        )

    async def test_set_pydantic(self) -> None:
        # Arrange
        model = MyModel(foo='bar')

        # Act
        await self.cache.set_pydantic('some_key', model)

        # Assert
        self.db_service_mock.query.assert_called_once_with(
            "DELETE FROM seqam_fh_dortmund_project_emulate.cache WHERE prefix = %(prefix)s AND key = %(key)s",
            {'prefix': 'test', 'key': 'some_key'}
        )
        self.db_service_mock.insert.assert_called_once_with(
            'seqam_fh_dortmund_project_emulate.cache',
            [['test', 'some_key', '{"foo":"bar"}']],
            ['prefix', 'key', 'value']
        )

    async def test_delete(self) -> None:
        # Act
        await self.cache.delete('some_key')

        # Assert
        self.db_service_mock.query.assert_called_once_with(
            "DELETE FROM seqam_fh_dortmund_project_emulate.cache WHERE prefix = %(prefix)s AND key = %(key)s",
            {'prefix': 'test', 'key': 'some_key'}
        )

if __name__ == '__main__':
    unittest.main()
