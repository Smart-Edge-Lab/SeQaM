#!/bin/bash

docker container prune
docker rmi "$(docker images | grep 'Yuri-SQPlatform:5000/')"
