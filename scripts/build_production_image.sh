#! /bin/bash
repositoryName="Chornuy/fast-api-oauth"
new_version="0.0.0"

docker buildx build -f .provisions/docker/fast-api/prod/Dockerfile -t "${repositoryName}:${new_version}-local"  --load .
echo "${repositoryName}:${new_version}-local"


#docker run Chornuy/fast-api-oauth:0.0.0-local
#docker run -d --rm \
#  --name inspect-fastapi \
#  --entrypoint sh \
#  Chornuy/fast-api-oauth:0.0.0-local  \
#  -c 'trap "exit 0" TERM INT; while true; do sleep 3600 & wait $!; done'
#
#
#uvicorn app.fast_api_app:app --host 0.0.0.0 --port 8080 --workers 2
