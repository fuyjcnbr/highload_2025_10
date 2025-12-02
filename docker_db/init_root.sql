

create extension pg_trgm;

create schema test_schema;

create table test_schema.users (
	id bigserial primary key  -- bigint primary key generated always as identity
	,username text --unique
	,password_hash text

	,name text
	,surname text
	,birth_dt date
	,sex text
	,hobby text
	,city text
	,pages text
);

create table test_schema.upload_f_names (
    username text,
    birth_dt date,
    city text
);

create table test_schema.friends (
	user_id bigint
	,friend_id bigint
	,primary key (user_id, friend_id)
);

create table test_schema.posts (
	post_id bigserial primary key
	,user_id bigint
	,post text
);

create table test_schema.upload_posts (
    post text
);



CREATE OR REPLACE FUNCTION test_schema.post_create(username_ text, post_ text)
RETURNS TABLE (msg text, id bigint) AS $$
declare
	i_ bigint;
	id_ bigint;
	post_id_ bigint;
BEGIN
	select a.id
	into id_
	from test_schema.users a
	where a.username = username_;

	insert into test_schema.posts (user_id, post)
	select id_, post_
	returning test_schema.posts.post_id
	into post_id_;

	return query values ('ok', post_id_);
END;
$$ LANGUAGE plpgsql;


CREATE OR REPLACE FUNCTION test_schema.post_get(username_ text, post_id_ int)
RETURNS TABLE (msg text, post text) AS $$
declare
	i_ bigint;
	user_id_ bigint;
	post_ text;
BEGIN
	select a.id
	into user_id_
	from test_schema.users a
	where a.username = username_;

	select a.post
	into post_
	from test_schema.posts a
	where a.user_id = user_id_
	and a.post_id = post_id_;

	return query values ('ok', post_);
END;
$$ LANGUAGE plpgsql;


CREATE OR REPLACE FUNCTION test_schema.post_update(username_ text, post_id_ int, post_ text)
RETURNS TABLE (msg text, id bigint) AS $$
declare
	i_ bigint;
	user_id_ bigint;
BEGIN
	select a.id
	into user_id_
	from test_schema.users a
	where a.username = username_;

	update test_schema.posts
	set post = post_
	where user_id = user_id_
	and post_id = post_id_;

	return query values ('ok', 0::bigint);
END;
$$ LANGUAGE plpgsql;


CREATE OR REPLACE FUNCTION test_schema.post_delete(username_ text, post_id_ int)
RETURNS TABLE (msg text, id bigint) AS $$
declare
	i_ bigint;
	user_id_ bigint;
BEGIN
	select a.id
	into user_id_
	from test_schema.users a
	where a.username = username_;

	delete from test_schema.posts
	where user_id = user_id_
	and post_id = post_id_;

	return query values ('ok', 0::bigint);
END;
$$ LANGUAGE plpgsql;


CREATE OR REPLACE FUNCTION test_schema.post_feed(username_ text, offset_ int, limit_ int)
RETURNS TABLE (post text, ord_ bigint) AS $$
declare
	i_ bigint;
	user_id_ bigint;
	post_id_ bigint;
BEGIN
	select a.id
	into user_id_
	from test_schema.users a
	where a.username = username_;

	return query
	with t as (
		select a.post
			,row_number() over (order by a.post_id desc) as ord_
		from test_schema.posts a
		where a.user_id = user_id_
	)
	select a.post
		,a.ord_
	from t a
	where a.ord_ > offset_
	limit limit_
	;

END;
$$ LANGUAGE plpgsql;



CREATE OR REPLACE FUNCTION test_schema.get_initial_posts(limit_ int)
RETURNS TABLE (
	username text
	,post_id bigint
	,post text
	,ord_ bigint
--	,max_ord_ bigint
) AS $$
declare
	i_ bigint;
	post_id_ bigint;
BEGIN
	return query
	with t as (
		select a.user_id
			,b.username
			,a.post_id
			,a.post
			,row_number() over (partition by a.user_id order by a.post_id desc) as row_
		from test_schema.posts a
		inner join test_schema.users b
		on a.user_id = b.id
	)
	select a.username
		,a.post_id
		,a.post
		,row_number() over (partition by a.user_id order by a.post_id) as ord_
--		,count(*) over (partition by a.user_id) as max_ord_
	from t a
	where a.row_ <= limit_
	order by 1, 3
	;

END;
$$ LANGUAGE plpgsql;


CREATE OR REPLACE FUNCTION test_schema.get_initial_posts_max(limit_ int)
RETURNS TABLE (
	username text
--	,min_ord bigint
	,max_ord bigint
) AS $$
declare
	i_ bigint;
	post_id_ bigint;
BEGIN
	return query
	with t as (
		select a.user_id
			,least(count(*), limit_) as max_ord
		from test_schema.posts a
		group by a.user_id
	)
	select b.username
		,a.max_ord
	from t a
	inner join test_schema.users b
	on a.user_id = b.id
	;

END;
$$ LANGUAGE plpgsql;




--CREATE OR REPLACE FUNCTION test_schema.get_users_posts_cnt(limit_ int)
--RETURNS TABLE (
--	user_id bigint
----	,post text
--	,cnt_ bigint
----	,max_ord_ bigint
--) AS $$
--declare
--	i_ bigint;
--	user_id_ bigint;
--	post_id_ bigint;
--BEGIN
--	return query
--	with t as (
--		select a.user_id
--			,a.post_id
--			,a.post
--			,row_number() over (partition by a.user_id order by a.post_id desc) as row_
--		from test_schema.posts a
--		where a.user_id = user_id_
--	)
--	select a.user_id
--		,a.post
--		,row_number() over (partition by a.user_id order by a.post_id) as ord_
----		,count(*) over (partition by a.user_id) as max_ord_
--	from t a
--	where a.row_ <= limit_
----	order by 1, 3
--	;
--
--END;
--$$ LANGUAGE plpgsql;












CREATE OR REPLACE FUNCTION test_schema.friend_add(username_ text, friend_name_ text)
RETURNS TABLE (msg text, id bigint) AS $$
declare
	i_ bigint;
	id_ bigint;
	friend_id_ bigint;
BEGIN
	select a.id
	into id_
	from test_schema.users a
	where a.username = username_;

	select a.id
	into friend_id_
	from test_schema.users a
	where a.username = friend_name_;

	if id_ is null then
		return query values ('no such friend id', null::bigint);
		return;
	end if;

	insert into test_schema.friends (user_id, friend_id)
	select id_, friend_id_
	on conflict do nothing
	returning test_schema.friends.friend_id
	into friend_id_;

	return query values ('ok', friend_id_);
END;
$$ LANGUAGE plpgsql;


CREATE OR REPLACE FUNCTION test_schema.friend_delete(username_ text, friend_name_ text)
RETURNS TABLE (msg text, id bigint) AS $$
declare
	i_ bigint;
	id_ bigint;
	friend_id_ bigint;
BEGIN
	select a.id
	into id_
	from test_schema.users a
	where a.username = username_;

	select a.id
	into friend_id_
	from test_schema.users a
	where a.username = friend_name_;

	if id_ is null then
		return query values ('no such friend id', null::bigint);
		return;
	end if;

	delete from test_schema.friends
	where user_id = id_
	and friend_id = friend_id_
	returning test_schema.friends.friend_id
	into friend_id_;

	return query values ('ok', friend_id_);
END;
$$ LANGUAGE plpgsql;







--create table test_schema.upload_f_names (
--    username text,
--    birth_dt date,
--    city text
--);

--create table test_schema.test_insert1 (
--	id bigserial primary key
--	,data text
--	,ts timestamp default clock_timestamp()
--	,host text
--);




CREATE OR REPLACE FUNCTION test_schema.backend_api_register_user(username_ text, password_hash_ text, name_ text)
RETURNS TABLE (msg text, id bigint) AS $$
declare
	i_ int;
	id_ bigint;
BEGIN
	select count(*)
	into i_
	from test_schema.users a
	where a.username = username_;

	if i_ > 0 then
		return query values ('user already exists', null::bigint);
		return;
	end if;

	insert into test_schema.users (username, password_hash, name)
	select username_, password_hash_, name_
	returning test_schema.users.id
	into id_;

	return query values ('ok', id_);
END;
$$ LANGUAGE plpgsql;


CREATE OR REPLACE FUNCTION test_schema.backend_api_login_user(username_ text, password_hash_ text)
RETURNS TABLE (msg text, id bigint, name text) AS $$
declare
	i_ int;
BEGIN
	select count(*)
	into i_
	from test_schema.users a
	where a.username = username_
	and a.password_hash = password_hash_;

	if i_ = 0 then
		return query values ('invalid creds', null::bigint, null);
	elsif i_ > 1 then
		return query values ('panic: > 1 user with the same creds', null::bigint, null);
	end if;

	return query
	select 'ok' as msg
		,a.id::bigint
		,a.name
	from test_schema.users a
	where a.username = username_
	and a.password_hash = password_hash_
	;

END;
$$ LANGUAGE plpgsql;


CREATE OR REPLACE FUNCTION test_schema.backend_api_get_profile_by_id(id_ bigint)
RETURNS TABLE (msg text, name text) AS $$
declare
	i_ int;
BEGIN
	select count(*)
	into i_
	from test_schema.users a
	where a.id = id_;

	if i_ = 0 then
		return query values ('invalid id', null);
	elsif i_ > 1 then
		return query values ('panic: > 1 user with the same ids', null);
	end if;

	return query
	select 'ok' as msg
		,a.name
	from test_schema.users a
	where a.id = id_
	;

END;
$$ LANGUAGE plpgsql;


CREATE OR REPLACE FUNCTION test_schema.backend_api_search_user_name_surname(name_ text, surname_ text)
RETURNS TABLE (id bigint, name text, surname text) AS $$
BEGIN

	return query
	select a.id
		,a.name
		,a.surname
	from test_schema.users a
	where lower(a.name) like lower(name_) || '%'
	and lower(a.surname) like lower(surname_) || '%'
	order by a.id
	;

END;
$$ LANGUAGE plpgsql;


