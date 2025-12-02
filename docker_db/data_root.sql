

truncate table test_schema.users;

insert into test_schema.users (birth_dt, city, name, surname, password_hash)
select birth_dt
	,city
	,split_part(username, ' ', 2) as name
	,split_part(username, ' ', 1) as surname
	,md5('lala') as password_hash
from test_schema.upload_f_names;

update test_schema.users set username = 'user' || id::text;

--select nextval(pg_get_serial_sequence('test_schema.users', 'id'));
--
--alter sequence test_schema.users_id_seq restart with 1;
--
--
--insert into test_schema.users (username, birth_dt, city, name, surname, password_hash)
--select 'user' || (lastval() + 1)::text
--	,birth_dt
--	,city
--	,split_part(username, ' ', 2) as name
--	,split_part(username, ' ', 1) as surname
--	,md5('lala') as password_hash
--from test_schema.upload_f_names;



truncate table test_schema.posts;

-- assign all posts randomly for first 7 users
insert into test_schema.posts (user_id, post)
with t as (
	select id as user_id
		,row_number() over () as row_
	from test_schema.users
	limit 7
), t1 as (
	select trunc(random() * 7 + 1) as row_
		,post
	from test_schema.upload_posts
)
select a.user_id
	,b.post
from t a
inner join t1 b
on a.row_ = b.row_;

