#!/bin/sh


psql postgresql://postgres:postgres@localhost:5432/postgres -c "drop database if exists test_db;"

psql postgresql://postgres:postgres@localhost:5432/postgres -c "create user root with password 'root'"

psql postgresql://postgres:postgres@localhost:5432/postgres -c "create database test_db owner root"

#psql postgresql://root:root@localhost:5432/test_db -a -f /init_db.sql

psql postgresql://root:root@localhost:5432/test_db -a -f /init_root.sql


iconv -f utf-8 -t utf-8 -c /initial_data/people.v2.csv > /tmp.csv 2>/dev/null
psql postgresql://postgres:postgres@localhost:5432/test_db -c  "copy test_schema.upload_f_names from STDIN with (delimiter ',');" < /tmp.csv

psql postgresql://postgres:postgres@localhost:5432/test_db -c  "copy test_schema.upload_posts from STDIN with (delimiter '|');" < /initial_data/posts.txt


psql postgresql://root:root@localhost:5432/test_db -a -f /data_root.sql
