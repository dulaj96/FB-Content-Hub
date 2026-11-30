"""
Movie Discovery Module for Inside Films.
Supports Multi-industry cinema (Hollywood, Bollywood, Malayalam, Telugu, Tamil, Korean, etc.)
and both All-Time Masterpieces + New Trending Releases.
Fetches verified movie details, ratings, synopsis, and posters:
1. Primary: TMDb API (if API key provided) with support for trending releases & regional cinema.
2. Curated Multi-Language Masterpieces list (English, Hindi, Malayalam, Telugu, Korean, etc.).
"""

import logging
import requests
from dataclasses import dataclass
from typing import List, Optional
from src.config import config

logger = logging.getLogger("inside_films")

@dataclass
class MovieItem:
    title: str
    year: str
    rating: str
    genres: str
    director: str
    cast: str
    synopsis: str
    poster_url: str
    theme: str # 'psychological_thriller', 'mind_bending', 'crime_masterpiece', 'sci_fi', 'emotional_drama'
    industry: str = "Hollywood"

# Curated Hall-of-Fame Masterpieces covering English, Korean, Malayalam, Hindi, Telugu cinema
CURATED_MASTERPIECES = [
    # --- Hollywood Masterpieces ---
    {
        "title": "Shutter Island",
        "year": "2010",
        "rating": "8.2/10",
        "genres": "Mystery, Psychological Thriller",
        "director": "Martin Scorsese",
        "cast": "Leonardo DiCaprio, Mark Ruffalo, Ben Kingsley",
        "synopsis": "In 1954, a U.S. Marshal investigates the disappearance of a murderer who escaped from a hospital for the criminally insane on a desolate Boston Harbor island, only to discover horrifying secrets about the facility—and himself.",
        "poster_url": "https://image.tmdb.org/t/p/w780/4GDy0PHYX3VRXUtwK5ysFbg3kEx.jpg",
        "theme": "Mind-bending Psychological Thriller",
        "industry": "Hollywood"
    },
    {
        "title": "Interstellar",
        "year": "2014",
        "rating": "8.7/10",
        "genres": "Sci-Fi, Adventure, Drama",
        "director": "Christopher Nolan",
        "cast": "Matthew McConaughey, Anne Hathaway, Jessica Chastain",
        "synopsis": "When Earth becomes uninhabitable in the future, a farmer and ex-NASA pilot, Joseph Cooper, is tasked to pilot a spacecraft, along with a team of researchers, to find a new planet for humans through a mysterious wormhole near Saturn.",
        "poster_url": "https://image.tmdb.org/t/p/w780/gEU2QniE6E77NI6lCU6MxlNBvIx.jpg",
        "theme": "Sci-Fi Emotional Masterpiece",
        "industry": "Hollywood"
    },
    {
        "title": "Prisoners",
        "year": "2013",
        "rating": "8.2/10",
        "genres": "Crime, Drama, Mystery",
        "director": "Denis Villeneuve",
        "cast": "Hugh Jackman, Jake Gyllenhaal, Viola Davis",
        "synopsis": "When Keller Dover's six-year-old daughter and her friend go missing on Thanksgiving, and the lead detective releases the only suspect due to lack of evidence, a desperate father decides to take the law into his own hands.",
        "poster_url": "https://image.tmdb.org/t/p/w780/uhviyknk5N0wcuh8fwNoRdrz6qJ.jpg",
        "theme": "Dark Crime Thriller",
        "industry": "Hollywood"
    },
    {
        "title": "The Prestige",
        "year": "2006",
        "rating": "8.5/10",
        "genres": "Drama, Mystery, Sci-Fi",
        "director": "Christopher Nolan",
        "cast": "Christian Bale, Hugh Jackman, Scarlett Johansson",
        "synopsis": "After a tragic accident in 1890s London, two stage magicians engage in a bitter rivalry to create the ultimate illusion: the teleportation trick, sacrificing everything they have to outwit each other.",
        "poster_url": "https://image.tmdb.org/t/p/w780/bdN3gXu48mpt7QoVTwmRI9Q27dr.jpg",
        "theme": "Mind Game Mystery",
        "industry": "Hollywood"
    },
    {
        "title": "Whiplash",
        "year": "2014",
        "rating": "8.5/10",
        "genres": "Drama, Music",
        "director": "Damien Chazelle",
        "cast": "Miles Teller, J.K. Simmons, Paul Reiser",
        "synopsis": "A promising young drummer enrolls at a cut-throat music conservatory where his dreams of greatness are mentored by an instructor who will stop at nothing to realize a student's potential, pushing him past physical and mental limits.",
        "poster_url": "https://image.tmdb.org/t/p/w780/7fn624j5lj3xTme2SgiLCeuedmO.jpg",
        "theme": "High-Tension Psychological Drama",
        "industry": "Hollywood"
    },
    {
        "title": "Se7en",
        "year": "1995",
        "rating": "8.6/10",
        "genres": "Crime, Drama, Mystery",
        "director": "David Fincher",
        "cast": "Brad Pitt, Morgan Freeman, Kevin Spacey",
        "synopsis": "Two detectives—a rookie and a veteran about to retire—hunt a serial killer who uses the seven deadly sins as his terrifying calling card and philosophical motive.",
        "poster_url": "https://image.tmdb.org/t/p/w780/6yoghtyTpznpBik8EngEmJskVUO.jpg",
        "theme": "Iconic Neo-Noir Mystery",
        "industry": "Hollywood"
    },

    # --- Korean Cinema Masterpieces ---
    {
        "title": "Parasite",
        "year": "2019",
        "rating": "8.5/10",
        "genres": "Drama, Thriller, Dark Comedy",
        "director": "Bong Joon-ho",
        "cast": "Song Kang-ho, Lee Sun-kyun, Cho Yeo-jeong",
        "synopsis": "A poor family schemes to become employed by a wealthy family by infiltrating their household and posing as unrelated, highly qualified individuals, leading to an unexpected series of shocking events.",
        "poster_url": "https://image.tmdb.org/t/p/w780/7IiTTgloJzvGI1TAYymCfbfl3vT.jpg",
        "theme": "Sensational Social Thriller",
        "industry": "Korean"
    },
    {
        "title": "Memories of Murder",
        "year": "2003",
        "rating": "8.1/10",
        "genres": "Crime, Drama, Mystery",
        "director": "Bong Joon-ho",
        "cast": "Song Kang-ho, Kim Sang-kyung, Roe-ha Kim",
        "synopsis": "In 1986, two relentlessly determined detectives struggle to solve South Korea's first documented serial murder case in a small rural province using primitive police techniques.",
        "poster_url": "https://image.tmdb.org/t/p/w780/mpxBCf0UfD08xT42jK3Y9N6yX20.jpg",
        "theme": "Korean True-Crime Classic",
        "industry": "Korean"
    },

    # --- Malayalam Cinema Masterpieces ---
    {
        "title": "Drishyam",
        "year": "2013",
        "rating": "8.3/10",
        "genres": "Crime, Drama, Thriller",
        "director": "Jeethu Joseph",
        "cast": "Mohanlal, Meena, Ansiba, Asha Sharath",
        "synopsis": "A simple cable operator goes to unimaginable lengths and devises a brilliant, airtight illusion to protect his beloved family after they commit an accidental crime.",
        "poster_url": "https://image.tmdb.org/t/p/w780/28fR6sYkU4F1x8K5rS5iCqFqK1V.jpg",
        "theme": "Ultimate Family Crime Thriller",
        "industry": "Malayalam"
    },
    {
        "title": "Manjummel Boys",
        "year": "2024",
        "rating": "8.3/10",
        "genres": "Adventure, Drama, Thriller",
        "director": "Chidambaram",
        "cast": "Soubin Shahir, Sreenath Bhasi, Balu Varghese",
        "synopsis": "A group of close friends from a small town in Kerala travel to Kodaikanal for a vacation, where one friend unexpectedly falls into the perilous, pitch-black Guna Caves, triggering an extraordinary rescue against all odds.",
        "poster_url": "https://image.tmdb.org/t/p/w780/bL322k5fT1fP9eU3hU3fTqM5h0R.jpg",
        "theme": "Real-Life Survival Miracle",
        "industry": "Malayalam"
    },

    # --- Hindi / Bollywood Masterpieces ---
    {
        "title": "Andhadhun",
        "year": "2018",
        "rating": "8.2/10",
        "genres": "Crime, Mystery, Thriller",
        "director": "Sriram Raghavan",
        "cast": "Ayushmann Khurrana, Tabu, Radhika Apte",
        "synopsis": "A series of mysterious events unfold in the life of a pianist who is pretending to be blind, after he unwittingly reports a murder that he witnessed in a former actor's home.",
        "poster_url": "https://image.tmdb.org/t/p/w780/dy3CzJlRAjFeZ9IqD69dYTaunbp.jpg",
        "theme": "Bollywood Black-Comedy Thriller",
        "industry": "Bollywood"
    },
    {
        "title": "Tumbbad",
        "year": "2018",
        "rating": "8.2/10",
        "genres": "Drama, Fantasy, Horror",
        "director": "Rahi Anil Barve",
        "cast": "Sohum Shah, Jyoti Malshe, Anita Date-Kelkar",
        "synopsis": "A mythological story about a human's greed for limitless gold, cursed by a demon god named Hastar, spanning three generations in a sinister ancestral mansion.",
        "poster_url": "https://image.tmdb.org/t/p/w780/4q299D2g6vTsmqfR1rVnS5eL8gR.jpg",
        "theme": "Visceral Mythological Masterpiece",
        "industry": "Bollywood"
    },

    # --- Telugu Cinema Masterpieces ---
    {
        "title": "RRR",
        "year": "2022",
        "rating": "8.0/10",
        "genres": "Action, Drama, Epic",
        "director": "S.S. Rajamouli",
        "cast": "N.T. Rama Rao Jr., Ram Charan, Alia Bhatt",
        "synopsis": "A fictitious story about two legendary revolutionaries and their journey away from home before they began fighting for their country in the 1920s.",
        "poster_url": "https://image.tmdb.org/t/p/w780/nEufeZlyAOLqO2brrs0yeMu1Qje.jpg",
        "theme": "High-Voltage Cinematic Spectacle",
        "industry": "Tollywood"
    }
]

def fetch_movie_candidates() -> List[MovieItem]:
    candidates = []

    # If user provided a TMDb API Key, fetch live trending movies & top-rated cinema across languages
    if config.tmdb_api_key:
        try:
            # 1. Trending releases of the week (New releases across all languages)
            url_trending = f"https://api.themoviedb.org/3/trending/movie/week?api_key={config.tmdb_api_key}"
            res = requests.get(url_trending, timeout=10)
            if res.status_code == 200:
                data = res.json()
                industry_map = {
                    "en": "Hollywood", "hi": "Bollywood", "ml": "Malayalam",
                    "te": "Tollywood", "ta": "Kollywood", "ko": "Korean", "ja": "Japanese"
                }
                for m in data.get("results", []):
                    # Filter out unreleased movies with 0 rating or missing poster
                    vote = m.get("vote_average", 0.0)
                    poster = m.get("poster_path")
                    overview = m.get("overview", "")
                    if not poster or not overview or vote < 5.5:
                        continue

                    lang = m.get("original_language", "en")
                    candidates.append(MovieItem(
                        title=m.get("title", ""),
                        year=m.get("release_date", "2024")[:4],
                        rating=f"{vote:.1f}/10",
                        genres="Trending Cinema Release",
                        director="Acclaimed Filmmaker",
                        cast="Star Cast",
                        synopsis=overview,
                        poster_url=f"https://image.tmdb.org/t/p/w780{poster}",
                        theme="Latest Trending Cinema Release",
                        industry=industry_map.get(lang, "World Cinema")
                    ))
                logger.info(f"Fetched {len(candidates)} released trending movies from TMDb API.")
        except Exception as e:
            logger.warning(f"TMDb fetch failed, falling back to curated multi-language collection: {e}")

    # Also append our Hall-of-Fame All-Time Masterpieces covering all industries
    for item in CURATED_MASTERPIECES:
        candidates.append(MovieItem(
            title=item["title"],
            year=item["year"],
            rating=item["rating"],
            genres=item["genres"],
            director=item["director"],
            cast=item["cast"],
            synopsis=item["synopsis"],
            poster_url=item["poster_url"],
            theme=item["theme"],
            industry=item.get("industry", "Hollywood")
        ))

    logger.info(f"Total {len(candidates)} movie candidates ready for review pipeline.")
    return candidates

