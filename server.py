from typing import Any, List
import sys
import hashlib
import re
import json
import asyncio
import aiopg
import aiohttp
import httpx
from dataclasses import dataclass, field, asdict
from random import randint

import uvicorn
import jwt
from pydantic import BaseModel, Field
from fastapi import FastAPI, Response, status, Request
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware

import valkey.asyncio as valkey


# from fastapi import FastAPI, APIRouter, Response, Request
# from starlette.background import BackgroundTask
# from fastapi.routing import APIRoute
# from starlette.types import Message
# from typing import Dict, Any
# import logging
#
#
# app = FastAPI()
# logging.basicConfig(filename="/info.log", level=logging.DEBUG)
# # logging.basicConfig(stream=sys.stdout, level=logging.DEBUG)
#
# # handler = logging.StreamHandler(sys.stdout)
# # handler.setLevel(logging.DEBUG)
# # formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
# # handler.setFormatter(formatter)
# # root.addHandler(handler)
#
#
#
# def log_info(req_body, res_body):
#     logging.info(req_body)
#     # logging.info(res_body)
#
#
# @app.middleware('http')
# async def some_middleware(request: Request, call_next):
#     req_body = await request.body()
#     # await set_body(request, req_body)  # not needed when using FastAPI>=0.108.0.
#     response = await call_next(request)
#
#     chunks = []
#     async for chunk in response.body_iterator:
#         chunks.append(chunk)
#     res_body = b''.join(chunks)
#
#     task = BackgroundTask(log_info, req_body, res_body)
#     return Response(
#         content=res_body,
#         status_code=response.status_code,
#         headers=dict(response.headers),
#         media_type=response.media_type,
#         background=task,
#     )




# PG_HOST = "localhost"
PG_HOST = "postgres16-host"
PG_DATABASE = "test_db"
PG_USER = "root"
PG_PASSWORD = "root"


SECERT_KEY = "SECERT_KEY"
ALGORITHM ="HS256"
ACCESS_TOKEN_EXPIRES_MINUTES = 800


DSN_MASTER = f'dbname={PG_DATABASE} user={PG_USER} password={PG_PASSWORD} host={PG_HOST} port=5432'

VALKEY_HOST = "valkey-host"
VALKEY_PORT = 6379
VALKEY_CACHE_LIMIT = 100




@dataclass
class PatroniNode:
    server_name: str
    host: str
    patroni_port: int
    postgres_port: int

PATRONI_NODES_LIST = [
    PatroniNode(server_name="patroni1", host="patroni1", patroni_port=8008, postgres_port=5432),
    PatroniNode(server_name="patroni2", host="patroni2", patroni_port=8008, postgres_port=5432),
    PatroniNode(server_name="patroni3", host="patroni3", patroni_port=8008, postgres_port=5432),
]


app = FastAPI()

# routes_to_reroute = [
#     "/",
# ]

origins = {
    "http://localhost",
    "http://localhost:3000",
}

app.add_middleware(
   CORSMiddleware,
    allow_origins = origins,
    allow_credentials =True,
    allow_methods = ["*"],
    allow_headers= ["*"],
)

class RegisterItem(BaseModel):
    username: str
    password: str
    name: str

class LoginItem(BaseModel):
    username: str
    password: str

class AuthorizedItem(BaseModel):
    username: str
    token: str

class Token(BaseModel):
    username: str
    id: int

class SearchByNameSurnameItem(BaseModel):
    name_prefix: str
    surname_prefix: str


class Friend(BaseModel):
    username: str
    friend_name: str

class PostId(BaseModel):
    username: str
    post_id: int

class Post(BaseModel):
    username: str
    post: str
    post_id: int = Field(default=0)


class PostFeedInput(BaseModel):
    username: str
    offset: int = Field(default=0)
    limit: int = Field(default=100)

@dataclass
class PostFeedElement:
    post_id: int
    post: str


class TestItem(BaseModel):
    data: str



app.tokens : dict[str, Token] = {}


def hash_func(s: str):
    res = hashlib.md5(s.encode('utf-8')).hexdigest()
    return res

def check_str(s: str) -> bool:
    return True
    # if (len(s) > 50 or s.find(";") >= 0
    #         or re.findall(r"(create|drop|select|insert|update|delete)", s)):
    #     return False
    # return True


# dsn = f'dbname={PG_DATABASE} user={PG_USER} password={PG_PASSWORD} host={PG_HOST} port=5000'

# async def get_patroni_cluster_info(host: str, port: str) -> dict[str, Any]:


# async def get_dsn() -> str:
#     async def get_patroni_cluster_info(host: str, port: str) -> dict[str, Any]:
#         for (host, port) in PATRONI_HOSTS_LIST:
#             try:
#                 d = get_patroni_cluster_info(host, port)
#                 break
#             except Exception as e:
#                 pass
#         return d

# __patroni = Patroni()


@dataclass
class CachePostData:
    ord: int
    post: str

    def to_json_str(self) -> str:
        d = {"ord": self.ord, "post": self.post}
        return json.dumps(d)

class Cache:
    # valkey:
    # f"{username}%{ord}": post_id
    # f"{username}%post_id%{post_id}": json(ord, post)
    # f"{username}%min_ord": min_ord
    # f"{username}%max_ord": max_ord

    def __init__(self):
        self.client = valkey.Valkey(host=VALKEY_HOST, port=VALKEY_PORT, db=0)

    def key_min_ord(self, username: str):
        return f"{username}%min_ord"

    def key_max_ord(self, username: str):
        return f"{username}%max_ord"

    def key_post_id(self, username: str, ord: int):
        return f"{username}%{ord}"

    def key_post(self, username: str, post_id: int):
        return f"{username}%post_id%{post_id}"


    async def _get_str_value(self, key: str):
        x = await self.client.get(key)
        return x.decode("utf-8")

    async def _get_int_value(self, key: str):
        x = await self.client.get(key)
        return int(x.decode("utf-8"))

    async def _get_cache_post_data_value(self, key: str):
        x = await self.client.get(key)
        print(f"=================================_get_cache_post_data_value x={x}")
        if not x:
            return None
        j = json.loads(x.decode("utf-8"))
        return CachePostData(ord=j["ord"], post=j["post"])

    async def close(self):
        await self.client.aclose()


    async def get_min_ord(self, username: str) -> int:
        key = self.key_min_ord(username)
        print(f"=================================get_min_ord key={key}")
        min_ord = await self._get_int_value(key)
        print(f"=================================get_min_ord min_ord={min_ord}")
        return min_ord

    async def get_max_ord(self, username: str) -> int:
        key = self.key_max_ord(username)
        print(f"=================================get_max_ord key={key}")
        max_ord = await self._get_int_value(key)
        print(f"=================================get_min_ord max_ord={max_ord}")
        return max_ord

    async def get_post_id(self, username: str, ord: int) -> int:
        key = self.key_post_id(username, ord)
        x = await self._get_int_value(key)
        return x

    async def get_post_data(self, username: str, post_id: int) -> CachePostData:
        key = self.key_post(username, post_id)
        print(f"=================================get_post_data key={key}")
        x = await self._get_cache_post_data_value(key)
        return x


    async def set_min_ord(self, username: str, min_ord: int):
        key = self.key_min_ord(username)
        await self.client.set(key, min_ord)

    async def set_max_ord(self, username: str, max_ord: int):
        key = self.key_max_ord(username)
        await self.client.set(key, max_ord)

    async def set_post_id(self, username: str, ord: int, post_id: int):
        key = self.key_post_id(username, ord)
        await self.client.set(key, post_id)

    async def set_post_data(self, username: str, ord: int, post_id: int, post: str):
        key = self.key_post(username, post_id)
        post_data = CachePostData(ord=ord, post=post)
        await self.client.set(key, post_data.to_json_str())


    async def is_post_id_in_cache(self, username: str, post_id: int):
        min_ord = await self.get_min_ord(username)
        min_post_id = await self.get_post_id(username, min_ord)
        return post_id >= min_post_id

    async def add_post(self, username: str, post_id: int, post: str):
        max_ord = await self.get_max_ord(username)
        ord = max_ord + 1
        await self.set_max_ord(username, ord)
        await self.set_post_id(username, ord, post_id)
        await self.set_post_data(username, ord, post_id, post)

    async def get_post(self, username: str, post_id: int) -> str:
        post_data = await self.get_post_data(username, post_id)
        if not post_data:
            return None
        return post_data.post

    async def update_post(self, username: str, post_id: int, post: str):
        post_data = await self.get_post_data(username, post_id)
        await self.set_post_data(username, post_data.ord, post_id, post)

    async def delete_post(self, username: str, post_id: int):
        post_data = await self.get_post_data(username, post_id)
        max_ord = await self.get_max_ord(username)

        await self.client.delete(self.key_max_ord(username))
        await self.client.delete(self.key_post_id(username, post_data.ord))
        await self.client.delete(self.key_post(username, post_id))

        for ord in range(post_data.ord, max_ord):
            post_id_tmp = await self.get_post_id(username, ord + 1)
            post_data_tmp = await self.get_post_data(username, post_id_tmp)

            await self.set_post_id(username, ord, post_id_tmp)
            await self.set_post_data(username, ord, post_id_tmp, post_data_tmp.post)

        await self.set_max_ord(username, max_ord - 1)

    async def post_feed(self, username: str, offset: int = 0, limit: int = 10) -> list[PostFeedElement]:
        min_ord = await self.get_min_ord(username)
        max_ord = await self.get_max_ord(username)
        print(f"=================================post_feed min_ord1={min_ord}")
        print(f"=================================post_feed max_ord1={max_ord}")

        max_ord = max_ord - offset
        min_ord = max(min_ord, max_ord - limit)
        print(f"=================================post_feed min_ord2={min_ord}")
        print(f"=================================post_feed max_ord2={max_ord}")
        res = []
        for ord in range(max_ord, min_ord, -1):
            print(f"=================================post_feed ord={ord}")
            post_id = await self.get_post_id(username, ord)
            post_data = await self.get_post_data(username, post_id)
            res.append(PostFeedElement(post_id=post_id, post=post_data.post))

        return res


async def query(query: str):
    dsn = DSN_MASTER
    if not dsn:
        return None
    try:
        async with asyncio.timeout(5):
            async with aiopg.connect(dsn) as con:
                async with con.cursor() as cursor:
                    await cursor.execute(query)
                    result = []
                    async for row in cursor:
                        result.append(row)
                    return result
    except Exception as e:
        return None


async def execute_sql(query: str):
    dsn = DSN_MASTER
    if not dsn:
        return None
    try:
        async with asyncio.timeout(5):
            async with aiopg.connect(dsn) as con:
                async with con.cursor() as cursor:
                    result = await cursor.execute(query)
                    return result
    except Exception as e:
        return None



# @app.middleware("http")
# async def some_middleware(request: Request, call_next):
#     if request.url.path in routes_to_reroute:
#         request.scope['path'] = '/welcome'
#         headers = dict(request.scope['headers'])
#         headers[b'custom-header'] = b'my custom header'
#         request.scope['headers'] = [(k, v) for k, v in headers.items()]
#
#     return await call_next(request)


@app.get("/health")
def read_root():
    # response.status_code = status.HTTP_201_CREATED
    return {"Hello": "World"}


@app.post("/user/register")
async def user_register(r: RegisterItem):
    data = jsonable_encoder(r)
    username_ = data["username"]
    password_hash_ = hash_func(data["password"])
    name_ = data["name"]

    if not check_str(username_) or not check_str(password_hash_) or not check_str(name_):
        return {"message": "possible SQL injection in parameters"}

    result = await asyncio.gather(
        query(f"""
        select *
        from test_schema.backend_api_register_user(
            username_ := '{username_}',
            password_hash_ := '{password_hash_}',
            name_ := '{name_}'
        )
        """),
    )
    first_row = result[0][0]
    d = {"password_hash": password_hash_}
    if first_row[0] == "ok":
        encoded_jwt = jwt.encode(d, SECERT_KEY, algorithm=ALGORITHM)
        app.encoded_jwt = encoded_jwt

        t = Token(username=username_, id=first_row[1])
        app.tokens[encoded_jwt] = t
        return {"token": encoded_jwt}
    else:
        return {"message": first_row[0]}


@app.post("/login")
async def login(l: LoginItem):
    data = jsonable_encoder(l)
    username_ = data["username"]
    password_hash_ = hash_func(data["password"])

    if not check_str(username_) or not check_str(password_hash_):
        return {"message": "possible SQL injection in parameters"}

    result = await asyncio.gather(
        query(f"""
        select *
        from test_schema.backend_api_login_user(
            username_ := '{username_}',
            password_hash_ := '{password_hash_}'
        )
        """),
    )
    first_row = result[0][0]
    d = {"password_hash": password_hash_}
    if first_row[0] == "ok":
        encoded_jwt = jwt.encode(d, SECERT_KEY, algorithm=ALGORITHM)
        app.encoded_jwt = encoded_jwt

        t = Token(username=username_, id=first_row[1])
        app.tokens[encoded_jwt] = t

        return {"token": encoded_jwt}
    else:
        return {"message": first_row[0]}


@app.get("/user/get/{token}")
async def user_get(token: str):
    if token not in app.tokens.keys():
        return {"message": "unknown token"}

    x = app.tokens[token]
    id = x.id
    result = await asyncio.gather(
        query(f"""
        select *
        from test_schema.backend_api_get_profile_by_id(id_ := {id})
        """),
    )
    first_row = result[0][0]
    if first_row[0] == "ok":
        return {"name": first_row[1]}
    else:
        return {"message": first_row[1]}


@app.post("/user/search")
async def search_by_name_surname(x: SearchByNameSurnameItem):
    data = jsonable_encoder(x)
    name_ = data["name_prefix"]
    surname_ = data["surname_prefix"]
    result = await asyncio.gather(
        query(f"""
        select *
        from test_schema.backend_api_search_user_name_surname(name_ := '{name_}', surname_ := '{surname_}')
        """),
    )
    # result2 = []
    # for row in result:
    #     row[1] = str(row[1])
    #     row[2] = str(row[2])
    #     result2.append(row)
    d = json.dumps(result)
    # unicodedata.normalize('NFKD', x).encode('ascii', 'ignore')
    return d


@app.post("/user/master/search")
async def search_by_name_surname_master(x: SearchByNameSurnameItem):
    data = jsonable_encoder(x)
    name_ = data["name_prefix"]
    surname_ = data["surname_prefix"]
    result = await asyncio.gather(
        query(f"""
        select *
        from test_schema.backend_api_search_user_name_surname(name_ := '{name_}', surname_ := '{surname_}')
        """),
    )
    d = json.dumps(result)
    return d




@app.post("/friend/add")
async def friend_add(x: Friend):
    data = jsonable_encoder(x)
    username_ = data["username"]
    friend_name_ = data["friend_name"]
    result = await asyncio.gather(
        query(f"""
        select *
        from test_schema.friend_add(username_ := '{username_}', friend_name_ := '{friend_name_}')
        """),
    )
    d = json.dumps(result)
    return d

@app.delete("/friend/delete")
async def friend_delete(x: Friend):
    data = jsonable_encoder(x)
    username_ = data["username"]
    friend_name_ = data["friend_name"]
    result = await asyncio.gather(
        query(f"""
        select *
        from test_schema.friend_delete(username_ := '{username_}', friend_name_ := '{friend_name_}')
        """),
    )
    d = json.dumps(result)
    return d





@app.get("/init_cache")
async def init_cache():
    result = await asyncio.gather(
        query(f"""
        select *
        from test_schema.get_initial_posts(limit_ := {VALKEY_CACHE_LIMIT})
        """),
    )
    result2 = await asyncio.gather(
        query(f"""
        select *
        from test_schema.get_initial_posts_max(limit_ := {VALKEY_CACHE_LIMIT})
        """),
    )
    client = valkey.Valkey(host=VALKEY_HOST, port=VALKEY_PORT, db=0)
    # valkey:
    # f"{username}%{ord}": post_id
    # f"{username}%post_id%{post_id}": post
    # f"{username}%min_ord": min_ord
    # f"{username}%max_ord": max_ord

    for row in result[0]:
        username = row[0]
        post_id = row[1]
        post = row[2]
        ord = row[3]
        await client.set(f"{username}%{ord}", post_id)
        js = json.dumps({"ord": ord, "post": post})
        await client.set(f"{username}%post_id%{post_id}", js)
        # print(f"init_cache row={row}")

    for row in result2[0]:
        username = row[0]
        max_ord = row[1]
        print(f"=================================init_cache username={username}")
        print(f"=================================init_cache max_ord={max_ord}")
        await client.set(f"{username}%min_ord", 1)
        await client.set(f"{username}%max_ord", max_ord)

        x = await client.get(f"{username}%max_ord")
        print(f"=================================init_cache max_ord read={x}")

    await client.aclose()
    return {"result": "cache initialized"}




@app.get("/post/get")
async def post_get(x: PostId):
    print(f"=================================post_get x.username={x.username}")

    c = Cache()
    post = await c.get_post(x.username, x.post_id)
    print(f"=================================post_get post={post}")
    await c.close()
    if post:
        d = json.dumps({"msg": "ok", "post": post})
    else:
        result = await asyncio.gather(
            query(f"""
            select *
            from test_schema.post_get(username_ := '{x.username}', post_id_ := {x.post_id})
            """),
        )
        d = json.dumps(result)
    return d

@app.post("/post/create")
async def post_create(x: Post):
    data = jsonable_encoder(x)
    username_ = data["username"]
    post_ = data["post"]
    result = await asyncio.gather(
        query(f"""
        select *
        from test_schema.post_create(username_ := '{username_}', post_ := '{post_}')
        """),
    )
    print(f"=================================post_create result={result}")
    post_id_ = int(result[0][0][1])

    c = Cache()
    await c.add_post(username_, post_id_, post_)
    await c.close()

    d = json.dumps(result)
    return d

@app.put("/post/update")
async def post_update(x: Post):
    result = await asyncio.gather(
        query(f"""
        select *
        from test_schema.post_update(username_ := '{x.username}', post_id_ := {x.post_id}, post_ := '{x.post}')
        
        --is_in_cache
        """),
    )

    c = Cache()
    await c.update_post(x.username, x.post_id, x.post)
    await c.close()

    d = json.dumps(result)
    return d

@app.delete("/post/delete")
async def post_delete(x: PostId):
    data = jsonable_encoder(x)
    username_ = data["username"]
    post_id_ = data["post_id"]
    result = await asyncio.gather(
        query(f"""
        select *
        from test_schema.post_delete(username_ := '{username_}', post_id_ := {post_id_})
        """),
    )

    c = Cache()
    await c.delete_post(username_, post_id_)
    await c.close()

    d = json.dumps(result)
    return d

@app.get("/post/feed")
async def post_feed(x: PostFeedInput):
    c = Cache()
    result = await c.post_feed(x.username, x.offset, x.limit)
    await c.close()
    li = [asdict(x) for x in result]
    print(f"=================================post_feed li={li}")
    d = json.dumps(li)
    return d












@app.post("/test/select1")
async def test_select1(t: TestItem):
    d = jsonable_encoder(t)
    data_ = d["data"]
    if not check_str(data_):
        return {"message": "possible SQL injection in parameters"}

    result = await asyncio.gather(
        query(f"""
        select *
        from test_schema.test_insert1
        where data = '{data_}'
        limit 2
        """),
    )
    return {"message": str(result)}

@app.post("/test/insert1")
async def test_insert1(t: TestItem):
    d = jsonable_encoder(t)
    data_ = d["data"]

    if not check_str(data_):
        return {"message": "possible SQL injection in parameters"}

    cluster = await Patroni().get_patroni_cluster_info()
    if not cluster:
        return {"message": "no cluster"}

    result = await asyncio.gather(
        execute_sql(f"""
        insert into test_schema.test_insert1 (data, host) values ('{data_}', '{cluster.leader.host}')
        """),
    )
    return {"message": "inserted"}

def receive_signal(signalNumber, frame):
    print("Received:", signalNumber)
    sys.exit()

@app.on_event("startup")
async def startup_event():
    import signal
    signal.signal(signal.SIGINT, receive_signal)


if __name__ == "__main__":
    uvicorn.run(app, port=8223, host="0.0.0.0")
