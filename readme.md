
## Собираем образ docker для rest приложения

```commandline
docker build --no-cache --squash -t highload_2025_10 -f Dockerfile.rest .
```

## Собираем образ docker для базы

```commandline
docker build --no-cache --squash -t db_highload_2025_10 -f docker_db/Dockerfile.db ./docker_db
```

## Запускаем docker compose

```commandline
docker compose -f docker-compose.yml up
```

(
в директории запуска должны находиться файлы для инициализации базы:
    people.v2.csv
    posts.txt    
)


## Инициализируем rest-сервис

```commandline
curl --header "Content-Type: application/json" \
  --request GET \
  http://localhost:8223/health

curl --header "Content-Type: application/json" \
  --request GET \
  http://localhost:8223/init_cache
```


## Проверяем работу rest-api

```commandline
curl --header "Content-Type: application/json" \
  --request POST \
  --data '{"username":"user1000022","post":"lala123"}' \
  http://localhost:8223/post/create

curl --header "Content-Type: application/json" \
  --request GET \
  --data '{"username":"user1000022", "post_id": "16798"}' \
  http://localhost:8223/post/get

curl --header "Content-Type: application/json" \
  --request PUT \
  --data '{"username":"user1000022", "post_id": "16798", "post": "data3"}' \
  http://localhost:8223/post/update

curl --header "Content-Type: application/json" \
  --request DELETE \
  --data '{"username":"user1000022", "post_id": "16798"}' \
  http://localhost:8223/post/delete

curl --header "Content-Type: application/json" \
  --request GET \
  --data '{"username":"user1000022", "offset": 3, "limit": 20}' \
  http://localhost:8223/post/feed


curl --header "Content-Type: application/json" \
  --request POST \
  --data '{"username":"user1000022","friend_name":"user1000023"}' \
  http://localhost:8223/friend/add

curl --header "Content-Type: application/json" \
  --request DELETE \
  --data '{"username":"user1000022","friend_name":"user1000023"}' \
  http://localhost:8223/friend/delete
```



