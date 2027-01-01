-- Garaje de Heat Hills Club. Va entero en Supabase > SQL Editor.
-- Socios: quién puede ver el garaje. Se entra en la lista con una invitación de otro socio.
create table if not exists public.socios (id uuid primary key references auth.users (id) on delete cascade);
alter table public.socios enable row level security;
revoke all on public.socios from anon, authenticated;

create or replace function public.es_socio() returns boolean language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.socios where id = auth.uid())
$$;
revoke all on function public.es_socio() from public, anon;
grant execute on function public.es_socio() to authenticated;

-- Invitaciones: valen una vez y siete días. Se guarda solo su huella
create table if not exists public.invitaciones (huella text primary key, caduca timestamptz not null);
alter table public.invitaciones enable row level security;
revoke all on public.invitaciones from anon, authenticated;

create or replace function public.garaje_invita() returns text language plpgsql volatile security definer set search_path = '' as $$
declare c text := replace(gen_random_uuid()::text, '-', '');
begin
  if not public.es_socio() then raise exception 'solo socios' using errcode = '42501'; end if;
  delete from public.invitaciones where caduca < now();
  insert into public.invitaciones values (encode(sha256(convert_to(c, 'UTF8')), 'hex'), now() + interval '7 days');
  return c;
end $$;
revoke all on function public.garaje_invita() from public, anon;
grant execute on function public.garaje_invita() to authenticated;

-- Con correo, sin una invitación buena no se crea el usuario. Con Google o Apple sí se crea, pero no ve nada hasta gastar una
create or replace function public.alta_con_invitacion() returns trigger language plpgsql security definer set search_path = '' as $$
begin
  delete from public.invitaciones where caduca > now()
    and huella = encode(sha256(convert_to(coalesce(new.raw_user_meta_data ->> 'invitacion', ''), 'UTF8')), 'hex');
  if found then insert into public.socios values (new.id);
  elsif coalesce(new.raw_app_meta_data ->> 'provider', 'email') = 'email' then raise exception 'invitacion no valida'; end if;
  return new;
end $$;
revoke all on function public.alta_con_invitacion() from public, anon, authenticated;
drop trigger if exists alta_con_invitacion on auth.users;
create trigger alta_con_invitacion after insert on auth.users for each row execute function public.alta_con_invitacion();

-- Gastar la invitación con el usuario ya creado
create or replace function public.garaje_acepta(c text) returns boolean language plpgsql volatile security definer set search_path = '' as $$
begin
  if auth.uid() is null then return false; end if;
  if public.es_socio() then return true; end if;
  delete from public.invitaciones where caduca > now() and huella = encode(sha256(convert_to(coalesce(c, ''), 'UTF8')), 'hex');
  if not found then return false; end if;
  insert into public.socios values (auth.uid());
  return true;
end $$;
revoke all on function public.garaje_acepta(text) from public, anon;
grant execute on function public.garaje_acepta(text) to authenticated;

create table if not exists public.garaje (
  col text not null check (col in ('coches', 'diario', 'gastos', 'gente')),
  id text not null check (length(id) < 80),
  datos jsonb not null check (jsonb_typeof(datos) = 'object' and pg_column_size(datos) < 60000),
  primary key (col, id)
);
alter table public.garaje enable row level security;
revoke all on public.garaje from anon;
grant select, insert, update, delete on public.garaje to authenticated;
drop policy if exists "socios" on public.garaje;
create policy "socios" on public.garaje for all to authenticated using ((select public.es_socio())) with check ((select public.es_socio()));

-- Cambia solo los campos enviados, para que dos personas no se pisen
create or replace function public.garaje_cambia(c text, i text, d jsonb) returns boolean language plpgsql security invoker set search_path = '' as $$
begin
  update public.garaje set datos = datos || d
    || case when d ? 'fans' then jsonb_build_object('fans', coalesce(datos -> 'fans', '{}') || (d -> 'fans')) else '{}' end
    || case when d ? 'chk' then jsonb_build_object('chk', coalesce(datos -> 'chk', '{}') || (d -> 'chk')) else '{}' end
  where col = c and id = i;
  return found;
end $$;
revoke all on function public.garaje_cambia(text, text, jsonb) from public, anon;
grant execute on function public.garaje_cambia(text, text, jsonb) to authenticated;

-- Fotos y vídeos, en privado
insert into storage.buckets (id, name, public, file_size_limit) values ('garaje', 'garaje', false, 52428800) on conflict (id) do nothing;
drop policy if exists "socios ven" on storage.objects;
drop policy if exists "socios suben" on storage.objects;
drop policy if exists "socios borran" on storage.objects;
create policy "socios ven" on storage.objects for select to authenticated using (bucket_id = 'garaje' and (select public.es_socio()));
create policy "socios suben" on storage.objects for insert to authenticated with check (bucket_id = 'garaje' and (select public.es_socio()));
create policy "socios borran" on storage.objects for delete to authenticated using (bucket_id = 'garaje' and (select public.es_socio()));
