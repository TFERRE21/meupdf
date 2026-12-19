create schema if not exists private;
create table private.registration_limits (bucket text primary key, expires timestamptz not null, hits int not null);
alter table private.registration_limits enable row level security;
create or replace function public.allow_registration(client_hash text) returns boolean language plpgsql security definer set search_path='' as $$
declare n int;
begin
 delete from private.registration_limits where expires < now();
 insert into private.registration_limits as t values(client_hash, now()+interval '1 hour',1)
 on conflict(bucket) do update set hits=t.hits+1 returning hits into n;
 return n<=10;
end; $$;
revoke all on function public.allow_registration(text) from public,anon,authenticated;
grant execute on function public.allow_registration(text) to service_role;