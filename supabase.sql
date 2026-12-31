-- Garaje de Heat Hills Club. Pégalo entero en Supabase > SQL Editor y pulsa Run.
-- Antes, cambia los dos correos de la línea «insert into public.socios».
create table if not exists public.socios (email text primary key);
alter table public.socios enable row level security;
revoke all on public.socios from anon, authenticated;
insert into public.socios (email) values (lower('TU-CORREO')), (lower('CORREO-DE-TU-AMIGO')) on conflict do nothing;

-- Solo los correos de arriba pueden ver o tocar algo, aunque alguien más se registre
create or replace function public.es_socio() returns boolean language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.socios where email = lower(auth.jwt() ->> 'email'))
$$;
revoke all on function public.es_socio() from public, anon;
grant execute on function public.es_socio() to authenticated;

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
