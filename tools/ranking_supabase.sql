-- TridentWave の共有ランキング(Supabase 用)
-- Supabase のプロジェクトの「SQL Editor」に、このファイルの中身を全部貼り付けて Run します(何度実行しても大丈夫)。
--
-- しくみ
--   scores    : 1回のプレイ = 1行。誰でも「見せてよい列」だけ読める(プレイヤー番号・IPは読めない)
--   直接の書き込みは誰にもできない。書き込みは submit_score() という窓口だけで、そこで中身を確かめる
--   (ブラウザのゲームなので、ズルを完全には防げない。明らかにおかしい記録をはじき、残りは管理画面で消す)

create table if not exists public.scores (
  id         bigint generated always as identity primary key,
  season     int         not null,
  mode       text        not null check (mode in ('normal', 'short')),
  name       text        not null check (char_length(name) between 1 and 8),
  score      int         not null check (score >= 0),
  time_sec   real        not null,
  clear      boolean     not null,
  titan      boolean     not null,
  heat       real        not null,
  lv         int         not null,
  kills      int         not null,
  bombs      int         not null,
  build      jsonb,
  device     text        check (device in ('pc', 'mobile')),
  player_id  uuid        not null,   -- ブラウザごとの番号(名前などは入らない)。公開しない
  ip_hash    text,                   -- 送ってきたIPのハッシュ(連続投稿を止めるため)。公開しない
  created_at timestamptz not null default now()
);
create index if not exists scores_board on public.scores (season, mode, score desc, id);
create index if not exists scores_player on public.scores (player_id, created_at);
create index if not exists scores_ip on public.scores (ip_hash, created_at);

-- 読み取り: 誰でも読めるが、見せてよい列だけ
alter table public.scores enable row level security;
drop policy if exists "anyone can read scores" on public.scores;
create policy "anyone can read scores" on public.scores for select using (true);
revoke all on public.scores from anon, authenticated;
grant select (id, season, mode, name, score, time_sec, clear, titan, heat, lv, kills, bombs, build, device, created_at)
  on public.scores to anon, authenticated;

-- 書き込みの窓口: 中身を確かめてから1行入れ、順位を返す
create or replace function public.submit_score(
  p_season int, p_mode text, p_name text, p_score int, p_time real, p_clear boolean, p_titan boolean,
  p_heat real, p_lv int, p_kills int, p_bombs int, p_build jsonb, p_device text, p_player uuid
) returns json
language plpgsql security definer set search_path = public as $$
declare
  max_score constant int := 6000000;   -- これより高い点は受け付けない(今の最高は150万点ほど。調整したらここも見直す)
  v_len  real := case p_mode when 'short' then 300 else 600 end;   -- そのモードのクリアまでの秒数
  v_ip   text;
  v_id   bigint;
  v_rank int;
begin
  p_name := btrim(coalesce(p_name, ''));
  if char_length(p_name) < 1 or char_length(p_name) > 8 then raise exception 'bad name'; end if;
  if p_name ~* '(https?:|www\.|://|\.com|\.jp)' then raise exception 'bad name'; end if;   -- 宣伝のURLなど
  if p_mode not in ('normal', 'short') then raise exception 'bad mode'; end if;
  if p_season is null or p_season < 1 then raise exception 'bad season'; end if;
  if p_time is null or p_time < 0 or p_time > v_len + 1 then raise exception 'bad time'; end if;
  if p_clear and p_time < v_len - 1 then raise exception 'bad clear'; end if;
  if p_score is null or p_score < 0 or p_score > max_score then raise exception 'bad score'; end if;
  if p_heat < 1 or p_heat > 8.01 then raise exception 'bad heat'; end if;
  if p_lv < 1 or p_lv > 200 or p_kills < 0 or p_kills > 100000 or p_bombs < 0 or p_bombs > 1000 then raise exception 'bad stats'; end if;
  if p_device is not null and p_device not in ('pc', 'mobile') then raise exception 'bad device'; end if;
  if p_build is not null and pg_column_size(p_build) > 4000 then raise exception 'bad build'; end if;

  -- 連続投稿を止める: 同じブラウザから15秒に1回まで、同じIPから1時間に40回まで
  v_ip := md5(coalesce(split_part(current_setting('request.headers', true)::json ->> 'x-forwarded-for', ',', 1), ''));
  if exists (select 1 from scores where player_id = p_player and created_at > now() - interval '15 seconds') then
    raise exception 'too fast';
  end if;
  if (select count(*) from scores where ip_hash = v_ip and created_at > now() - interval '1 hour') >= 40 then
    raise exception 'too many';
  end if;

  insert into scores (season, mode, name, score, time_sec, clear, titan, heat, lv, kills, bombs, build, device, player_id, ip_hash)
  values (p_season, p_mode, p_name, p_score, p_time, p_clear, p_titan, p_heat, p_lv, p_kills, p_bombs, p_build, p_device, p_player, v_ip)
  returning id into v_id;

  select count(*) + 1 into v_rank from scores
   where season = p_season and mode = p_mode and (score > p_score or (score = p_score and id < v_id));   -- 同点は先に登録した人が上
  return json_build_object('id', v_id, 'rank', v_rank);
end;
$$;
revoke all on function public.submit_score(int, text, text, int, real, boolean, boolean, real, int, int, int, jsonb, text, uuid) from public;
grant execute on function public.submit_score(int, text, text, int, real, boolean, boolean, real, int, int, int, jsonb, text, uuid) to anon, authenticated;
