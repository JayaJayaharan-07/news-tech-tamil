-- PostgreSQL / Supabase schema. Run once in the Supabase SQL Editor.
create extension if not exists pg_trgm;

create table if not exists articles (
  id           bigserial primary key,
  source       text    not null check (source in ('dailythanthi','thanthitv','maalai_malar','dtnext')),
  language     text    not null check (language in ('ta','en')),
  title        text    not null,
  description  text    not null default '',
  url          text    not null unique,
  image_url    text,
  category     text    not null,
  is_breaking  boolean not null,
  published_ts bigint,
  sort_ts      bigint  not null,
  fetched_ts   bigint  not null,
  title_hash   text    not null unique,
  search_text  text    not null
);

create index if not exists articles_sort   on articles (sort_ts);
create index if not exists articles_search on articles using gin (search_text gin_trgm_ops);

-- Only the backend reads this table. RLS with no policies blocks Supabase's public API keys.
alter table articles enable row level security;
