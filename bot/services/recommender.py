"""Модульная рекомендательная система и движок хештегов для FrankPhoto (v28).

Архитектура разделена на 4 независимых компонента:
1. Hashtag Engine — нормализация, алиасы, защита от спама, популярные/похожие теги, автодополнение.
2. UserInterestProfile — накопление положительных/отрицательных сигналов с временным затуханием.
3. Multi-Factor Scorer — ранжирование «Для тебя», «Тренды (1ч/24ч/7д)» и «Похожие публикации».
4. Diversity Re-Ranker — ограничение подряд идущих постов одного автора/игры и exploration-слоты.
"""

from __future__ import annotations

import hashlib
import math
import re
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable

MAX_TAGS_PER_POST = 10
MIN_TAG_LEN = 2
MAX_TAG_LEN = 32
INTEREST_HALF_LIFE_DAYS = 14.0
RECENT_SEEN_COOLDOWN_SECONDS = 6 * 3600.0  # 6 часов: затем публикация может вернуться в ленту

# Канонические алиасы для разных вариантов написания одного и того же тега
TAG_ALIASES: dict[str, str] = {
    "gtav": "gta5",
    "gta_5": "gta5",
    "gta_v": "gta5",
    "grandtheftauto5": "gta5",
    "grandtheftautov": "gta5",
    "гта5": "gta5",
    "гта": "gta5",
    "cp2077": "cyberpunk2077",
    "cyberpunk": "cyberpunk2077",
    "киберпанк": "cyberpunk2077",
    "rdr": "rdr2",
    "reddead2": "rdr2",
    "reddeadredemption2": "rdr2",
    "stalker2": "stalker",
    "сталкер": "stalker",
    "сталкер2": "stalker",
    "mc": "minecraft",
    "майнкрафт": "minecraft",
    "роблокс": "roblox",
    "фоллаут": "fallout",
    "fallout4": "fallout",
    "falloutnv": "fallout",
    "скрин": "screenshots",
    "скрины": "screenshots",
    "скриншот": "screenshots",
    "скриншоты": "screenshots",
    "screenshot": "screenshots",
    "фоторежим": "photomode",
    "мод": "mods",
    "моды": "mods",
    "mod": "mods",
    "авто": "cars",
    "машины": "cars",
    "тачки": "cars",
    "car": "cars",
    "природа": "nature",
    "смешное": "funny",
    "мем": "funny",
    "мемы": "funny",
    "memes": "funny",
    "обои": "wallpaper",
    "wallpapers": "wallpaper",
}

DEFAULT_SUGGESTED_TAGS: tuple[str, ...] = (
    "gta5",
    "minecraft",
    "cyberpunk2077",
    "stalker",
    "rdr2",
    "roblox",
    "fallout",
    "screenshots",
    "photomode",
    "mods",
    "cars",
    "nature",
    "funny",
    "wallpaper",
)

_TAG_CLEAN_RE = re.compile(r"[^\wа-яёА-ЯЁ0-9]+", re.UNICODE)
_INLINE_TAG_RE = re.compile(r"(?:^|[\s,;(])#([A-Za-zА-Яа-яЁё0-9_\-]{2,32})", re.UNICODE)


def normalize_tag(raw: str) -> str:
    """Приводит хештег к единому каноническому виду без дубликатов по регистру/пробелам."""
    cleaned = _TAG_CLEAN_RE.sub("", (raw or "").strip().lstrip("#").lower()).replace("_", "")
    if not cleaned or len(cleaned) < MIN_TAG_LEN or len(cleaned) > MAX_TAG_LEN:
        return ""
    if cleaned.isdigit():
        return ""
    return TAG_ALIASES.get(cleaned, cleaned)


def normalize_game(raw: str) -> str:
    """Нормализует название игры для сопоставления интересов."""
    cleaned = re.sub(r"\s+", " ", (raw or "").strip().lower())
    if not cleaned:
        return ""
    alias = TAG_ALIASES.get(_TAG_CLEAN_RE.sub("", cleaned), "")
    return alias or cleaned[:60]


def parse_hashtags(raw: str | Iterable[str] | None, *, extra_text: str = "") -> list[str]:
    """Извлекает, нормализует, дедуплицирует и ограничивает список хештегов (защита от спама)."""
    candidates: list[str] = []
    if isinstance(raw, str):
        for token in re.split(r"[\s,;]+", raw):
            if token.strip():
                candidates.append(token)
    elif raw is not None:
        for item in raw:
            if isinstance(item, str) and item.strip():
                candidates.append(item)

    if extra_text:
        for m in _INLINE_TAG_RE.finditer(extra_text):
            candidates.append(m.group(1))

    result: list[str] = []
    seen: set[str] = set()
    for cand in candidates:
        tag = normalize_tag(cand)
        if not tag or tag in seen:
            continue
        seen.add(tag)
        result.append(tag)
        if len(result) >= MAX_TAGS_PER_POST:
            break
    return result


# === Компонент 2: Профиль интересов пользователя ===

SIGNAL_WEIGHTS: dict[str, float] = {
    "open_album": 0.8,
    "flip_photo": 0.45,
    "tag_click": 1.2,
    "profile_open": 0.9,
    "like": 2.2,
    "save": 2.8,
    "share": 2.4,
    "follow": 3.5,
    "skip": -0.65,
    "dislike": -2.6,
    "hide": -4.2,
    "report": -5.0,
}


@dataclass(slots=True)
class UserInterestProfile:
    """Накопленный профиль предпочтений пользователя с временным затуханием."""

    tags: dict[str, float] = field(default_factory=dict)
    games: dict[str, float] = field(default_factory=dict)
    authors: dict[str, float] = field(default_factory=dict)
    seen_at: dict[str, float] = field(default_factory=dict)  # album_code -> unix timestamp
    updated_at: float = 0.0

    def apply_decay(self, now: float | None = None) -> None:
        ts = now if now is not None else time.time()
        if self.updated_at <= 0:
            self.updated_at = ts
            return
        elapsed_days = max(0.0, (ts - self.updated_at) / 86400.0)
        if elapsed_days < 0.05:
            return
        factor = math.pow(0.5, elapsed_days / INTEREST_HALF_LIFE_DAYS)
        self.tags = {k: round(v * factor, 4) for k, v in self.tags.items() if abs(v * factor) >= 0.05}
        self.games = {k: round(v * factor, 4) for k, v in self.games.items() if abs(v * factor) >= 0.05}
        self.authors = {k: round(v * factor, 4) for k, v in self.authors.items() if abs(v * factor) >= 0.05}
        self.updated_at = ts

    def record_signal(
        self,
        signal: str,
        *,
        tags: Iterable[str] = (),
        game: str = "",
        author_id: int | None = None,
        album_code: str = "",
        dwell_seconds: float = 0.0,
        now: float | None = None,
    ) -> None:
        ts = now if now is not None else time.time()
        self.apply_decay(ts)

        if signal == "dwell":
            sec = max(0.0, min(float(dwell_seconds or 0.0), 30.0))
            if sec < 1.5:
                delta = -0.55  # быстрый пролист
            else:
                delta = min(1.6, 0.25 + math.log1p(sec) * 0.38)
        else:
            delta = SIGNAL_WEIGHTS.get(signal, 0.0)

        if delta != 0.0:
            for raw_t in tags:
                t = normalize_tag(raw_t)
                if t:
                    self.tags[t] = round(max(-8.0, min(20.0, self.tags.get(t, 0.0) + delta)), 4)
            ng = normalize_game(game)
            if ng:
                self.games[ng] = round(max(-8.0, min(20.0, self.games.get(ng, 0.0) + delta * 1.15)), 4)
            if author_id is not None and author_id > 0:
                ak = str(author_id)
                self.authors[ak] = round(max(-8.0, min(20.0, self.authors.get(ak, 0.0) + delta * 0.9)), 4)

        if album_code:
            self.seen_at[album_code] = ts

        self._trim()
        self.updated_at = ts

    def _trim(self) -> None:
        if len(self.tags) > 60:
            self.tags = dict(sorted(self.tags.items(), key=lambda kv: abs(kv[1]), reverse=True)[:60])
        if len(self.games) > 30:
            self.games = dict(sorted(self.games.items(), key=lambda kv: abs(kv[1]), reverse=True)[:30])
        if len(self.authors) > 40:
            self.authors = dict(sorted(self.authors.items(), key=lambda kv: abs(kv[1]), reverse=True)[:40])
        if len(self.seen_at) > 200:
            self.seen_at = dict(sorted(self.seen_at.items(), key=lambda kv: kv[1], reverse=True)[:200])

    def to_dict(self) -> dict[str, Any]:
        return {
            "tags": dict(self.tags),
            "games": dict(self.games),
            "authors": dict(self.authors),
            "seen_at": {k: int(v) for k, v in self.seen_at.items()},
            "updated_at": int(self.updated_at),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> UserInterestProfile:
        if not isinstance(data, dict):
            return cls()
        return cls(
            tags={str(k): float(v) for k, v in (data.get("tags") or {}).items() if isinstance(v, (int, float))},
            games={str(k): float(v) for k, v in (data.get("games") or {}).items() if isinstance(v, (int, float))},
            authors={str(k): float(v) for k, v in (data.get("authors") or {}).items() if isinstance(v, (int, float))},
            seen_at={str(k): float(v) for k, v in (data.get("seen_at") or {}).items() if isinstance(v, (int, float))},
            updated_at=float(data.get("updated_at", 0.0) or 0.0),
        )


# === Компонент 3: Аналитика тегов и многофакторное ранжирование ===

def _parse_iso_ts(created_at: str) -> float:
    try:
        dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except Exception:
        return 0.0


def compute_popular_hashtags(records: Iterable[Any], *, limit: int = 20) -> list[dict[str, Any]]:
    """Возвращает популярные хештеги с учётом количества публикаций и их вовлечённости."""
    counts: Counter[str] = Counter()
    scores: defaultdict[str, float] = defaultdict(float)
    for rec in records:
        rec_eng = 1.0 + rec.reaction_counts().get("👍", 0) * 0.5 + len(rec.saves) * 0.7 + math.log1p(rec.views) * 0.3
        for t in getattr(rec, "hashtags", ()):
            counts[t] += 1
            scores[t] += rec_eng
    ranked = sorted(counts.keys(), key=lambda t: (scores[t], counts[t]), reverse=True)[:limit]
    return [{"tag": t, "count": counts[t], "score": round(scores[t], 2)} for t in ranked]


def compute_related_hashtags(records: Iterable[Any], target_tag: str, *, limit: int = 10) -> list[dict[str, Any]]:
    """Находит похожие хештеги по совместной встречаемости (co-occurrence) и общим играм."""
    norm = normalize_tag(target_tag)
    if not norm:
        return []
    co: Counter[str] = Counter()
    games_with_tag: set[str] = set()
    rec_list = list(records)
    for rec in rec_list:
        tags = getattr(rec, "hashtags", ())
        if norm in tags:
            ng = normalize_game(getattr(rec, "game", ""))
            if ng:
                games_with_tag.add(ng)
            for t in tags:
                if t != norm:
                    co[t] += 3
    if games_with_tag:
        for rec in rec_list:
            if normalize_game(getattr(rec, "game", "")) in games_with_tag:
                for t in getattr(rec, "hashtags", ()):
                    if t != norm:
                        co[t] += 1
    return [{"tag": t, "score": c} for t, c in co.most_common(limit)]


def suggest_hashtags(records: Iterable[Any], prefix: str, *, limit: int = 8) -> list[str]:
    """Автоподсказки хештегов по префиксу (живые теги + базовый игровой словарь)."""
    clean_prefix = normalize_tag(prefix) if len((prefix or "").strip().lstrip("#")) >= 2 else (prefix or "").strip().lstrip("#").lower()
    popular = [item["tag"] for item in compute_popular_hashtags(records, limit=60)]
    pool: list[str] = []
    seen: set[str] = set()
    for t in popular + list(DEFAULT_SUGGESTED_TAGS):
        if t not in seen:
            seen.add(t)
            pool.append(t)
    if not clean_prefix:
        return pool[:limit]
    starts = [t for t in pool if t.startswith(clean_prefix)]
    contains = [t for t in pool if clean_prefix in t and t not in starts]
    return (starts + contains)[:limit]


def _engagement_quality(rec: Any) -> float:
    """Качество взаимодействия: даёт шанс публикациям с малым числом просмотров, но высоким откликом."""
    counts = rec.reaction_counts()
    likes = counts.get("👍", 0)
    dislikes = counts.get("👎", 0)
    saves = len(rec.saves)
    comments = len(rec.comments)
    shares = int(getattr(rec, "shares", 0) or 0)
    downloads = int(getattr(rec, "downloads", 0) or 0)
    clicks = int(getattr(rec, "clicks", 0) or 0)
    views = max(0, int(getattr(rec, "views", 0) or 0))

    positive = likes * 3.0 + saves * 4.0 + comments * 2.2 + shares * 3.2 + downloads * 2.4 + clicks * 0.4
    net = positive - dislikes * 2.8
    # Сглаженная эффективность (высокий engagement rate при малых просмотрах тоже даёт высокий балл)
    rate_score = net / math.pow(views + 6.0, 0.58)
    volume_score = math.log1p(max(0.0, net)) * 0.75 + math.log1p(views) * 0.25
    return rate_score * 2.2 + volume_score


def score_trending(rec: Any, *, window: str = "24h", now: float | None = None) -> float:
    """Скорость набора популярности за окно (1h / 24h / 7d) + свежесть, без «вечного топа» старых постов."""
    ts = now if now is not None else time.time()
    window_sec = {"1h": 3600.0, "24h": 86400.0, "7d": 7 * 86400.0}.get(window, 86400.0)
    created_ts = _parse_iso_ts(rec.created_at)
    age_hours = max(0.2, (ts - created_ts) / 3600.0) if created_ts else 48.0

    # Просмотры в выбранном окне (скорость набора)
    events = getattr(rec, "view_events", ()) or ()
    recent_views = sum(
        1
        for ev_ts in events
        if (ts - window_sec) <= float(ev_ts) <= ts
    )
    velocity = recent_views / max(1.0, window_sec / 3600.0)

    quality = _engagement_quality(rec)
    # Гравитационное затухание по возрасту публикации (новые тренды обходят старые)
    gravity = 1.65 if window == "1h" else (1.35 if window == "24h" else 1.05)
    freshness = 1.0 / math.pow(age_hours + 2.0, gravity * 0.45)
    return (quality + velocity * 3.5 + math.log1p(recent_views) * 1.4) * freshness


def score_for_you(
    rec: Any,
    profile: UserInterestProfile | None,
    *,
    followed_authors: set[int] | None = None,
    viewer_id: int | None = None,
    now: float | None = None,
) -> float:
    """Многофакторная оценка релевантности публикации для конкретного пользователя."""
    ts = now if now is not None else time.time()
    created_ts = _parse_iso_ts(rec.created_at)
    age_hours = max(0.2, (ts - created_ts) / 3600.0) if created_ts else 72.0

    quality = _engagement_quality(rec)
    freshness = 3.2 / math.pow(age_hours + 3.0, 0.42)

    affinity = 0.0
    seen_penalty = 0.0
    if profile is not None:
        tags = getattr(rec, "hashtags", ()) or ()
        if tags:
            tag_sum = sum(profile.tags.get(t, 0.0) for t in tags)
            affinity += (tag_sum / math.sqrt(len(tags))) * 1.45
        ng = normalize_game(getattr(rec, "game", ""))
        if ng:
            affinity += profile.games.get(ng, 0.0) * 1.35
        affinity += profile.authors.get(str(rec.owner_id), 0.0) * 1.15

        last_seen = profile.seen_at.get(rec.code, 0.0)
        if last_seen > 0:
            since_seen = max(0.0, ts - last_seen)
            if since_seen < RECENT_SEEN_COOLDOWN_SECONDS:
                # Сильный штраф за недавно показанный пост, плавно ослабевающий за 6 часов
                seen_penalty = 8.5 * (1.0 - since_seen / RECENT_SEEN_COOLDOWN_SECONDS)

    follow_bonus = 2.6 if (followed_authors and rec.owner_id in followed_authors) else 0.0

    # Небольшой бонус открытия для малоизвестных, но качественных свежих публикаций
    views = int(getattr(rec, "views", 0) or 0)
    undiscovered_boost = 1.3 if (views < 25 and age_hours < 72.0 and quality > 0.5) else 0.0

    # Детерминированный почасовой jitter для естественного обновления выдачи (без хаоса при пагинации)
    bucket = int(ts // 3600)
    seed = f"{viewer_id or 0}:{bucket}:{rec.code}".encode("utf-8")
    jitter = (int(hashlib.blake2b(seed, digest_size=2).hexdigest(), 16) / 65535.0) * 0.9

    return quality * 1.25 + freshness + affinity + follow_bonus + undiscovered_boost + jitter - seen_penalty


def score_similar(source: Any, candidate: Any) -> float:
    """Оценка схожести двух публикаций (хештеги + игра + автор + качество)."""
    if source.code == candidate.code:
        return -1.0
    s_tags = set(getattr(source, "hashtags", ()) or ())
    c_tags = set(getattr(candidate, "hashtags", ()) or ())
    overlap = len(s_tags & c_tags)
    union = len(s_tags | c_tags) or 1
    jaccard = overlap / union

    same_game = 1.0 if (
        normalize_game(getattr(source, "game", ""))
        and normalize_game(getattr(source, "game", "")) == normalize_game(getattr(candidate, "game", ""))
    ) else 0.0
    same_author = 0.45 if source.owner_id == candidate.owner_id else 0.0
    quality = min(3.0, max(0.0, _engagement_quality(candidate) * 0.25))
    return jaccard * 6.0 + overlap * 1.4 + same_game * 3.5 + same_author + quality


# === Компонент 4: Разнообразие выдачи (Diversity Re-Ranker) ===

def diversify_feed(scored_records: list[tuple[Any, float]]) -> list[Any]:
    """Переупорядочивает ранжированный список, чтобы избежать однообразия и подряд идущих постов одного автора/игры."""
    if len(scored_records) <= 2:
        return [r for r, _ in scored_records]

    pool = list(scored_records)
    result: list[Any] = []
    recent_authors: list[int] = []
    recent_games: list[str] = []
    recent_primary_tags: list[str] = []

    while pool:
        best_idx = 0
        best_adj = -1e9
        # На каждом 5-м слоте слегка повышаем шанс свежей/малоизвестной публикации из другой категории
        explore_slot = len(result) > 0 and (len(result) % 5 == 4)

        search_limit = min(len(pool), 24)
        for i in range(search_limit):
            rec, base_score = pool[i]
            adj = base_score
            game = normalize_game(getattr(rec, "game", ""))
            tags = getattr(rec, "hashtags", ()) or ()
            primary_tag = tags[0] if tags else ""

            # Жёсткий приоритет: не ставить 2 поста одного автора подряд, если в окне есть другие авторы
            if recent_authors and recent_authors[-1] == rec.owner_id:
                adj -= 1000.0
            elif rec.owner_id in recent_authors[-3:]:
                adj -= 2.2

            # Ограничиваем повторение одной игры / одного главного тега подряд
            if game and len(recent_games) >= 2 and recent_games[-1] == game and recent_games[-2] == game:
                adj -= 5.0
            elif game and recent_games and recent_games[-1] == game:
                adj -= 1.6

            if primary_tag and len(recent_primary_tags) >= 2 and recent_primary_tags[-1] == primary_tag and recent_primary_tags[-2] == primary_tag:
                adj -= 4.5

            if explore_slot:
                if int(getattr(rec, "views", 0) or 0) < 30:
                    adj += 2.4
                if game and game not in recent_games[-4:]:
                    adj += 1.8

            if adj > best_adj:
                best_adj = adj
                best_idx = i

        chosen, _ = pool.pop(best_idx)
        result.append(chosen)
        recent_authors.append(chosen.owner_id)
        recent_games.append(normalize_game(getattr(chosen, "game", "")))
        c_tags = getattr(chosen, "hashtags", ()) or ()
        recent_primary_tags.append(c_tags[0] if c_tags else "")

    return result
