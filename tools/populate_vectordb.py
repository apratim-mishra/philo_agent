#!/usr/bin/env python3
"""
Populate the Pinecone vector database with personality texts.

This script:
1. Downloads source texts for a personality (if configured)
2. Chunks the text according to the personality's strategy
3. Embeds and upserts chunks to Pinecone

Usage:
    python tools/populate_vectordb.py --personality plato
    python tools/populate_vectordb.py --all
    python tools/populate_vectordb.py --personality marcus_aurelius --data-dir ./data/raw
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()

import argparse
import re
import requests
from typing import Iterator

from philoagents.config import settings
from philoagents.domain.personalities import personality_loader, Personality
from philoagents.infrastructure.vectordb import PineconeStore


def clean_text(text: str) -> str:
    """Clean raw text for chunking."""
    text = text.replace('\r\n', '\n')
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r' {2,}', ' ', text)
    return text.strip()


def chunk_sliding_window(
    text: str,
    chunk_size: int = 300,
    overlap: int = 50,
) -> Iterator[str]:
    """Chunk text using sliding window by word count."""
    words = text.split()
    step = max(1, chunk_size - overlap)
    
    for i in range(0, len(words), step):
        chunk = ' '.join(words[i:i + chunk_size])
        if chunk:
            yield chunk


def chunk_by_delimiter(text: str, delimiter: str = "\n\n") -> Iterator[str]:
    """Chunk text by a delimiter (paragraph, letter, etc)."""
    for chunk in text.split(delimiter):
        cleaned = chunk.strip()
        if cleaned:
            yield cleaned


def chunk_by_chapter(text: str, chapter_marker: str = "Chapter") -> Iterator[str]:
    """Chunk text by chapter markers."""
    parts = re.split(f'({chapter_marker}\\s*\\d*)', text, flags=re.IGNORECASE)
    
    current_chapter = ""
    for part in parts:
        if re.match(f'{chapter_marker}\\s*\\d*', part, re.IGNORECASE):
            if current_chapter:
                yield current_chapter.strip()
            current_chapter = part
        else:
            current_chapter += part
    
    if current_chapter.strip():
        yield current_chapter.strip()


def chunk_text(text: str, personality: Personality) -> list[dict]:
    """Chunk text according to personality's strategy."""
    strategy = personality.chunk_strategy
    text = clean_text(text)
    
    if strategy.method == "delimiter":
        delimiter = strategy.delimiter or "\n\n"
        chunks = list(chunk_by_delimiter(text, delimiter))
    elif strategy.method == "chapter":
        marker = strategy.chapter_marker or "Chapter"
        chunks = list(chunk_by_chapter(text, marker))
    else:  # Default: sliding_window
        chunks = list(chunk_sliding_window(
            text,
            chunk_size=strategy.chunk_size,
            overlap=strategy.overlap,
        ))
    
    # Filter by size
    min_size = strategy.min_chunk_size or 50
    max_size = strategy.max_chunk_size or 5000
    
    filtered = []
    for chunk in chunks:
        if min_size <= len(chunk) <= max_size:
            filtered.append({"text": chunk})
    
    return filtered


def download_source(url: str) -> str:
    """Download text from a URL."""
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        return response.text
    except Exception as e:
        print(f"  Error downloading {url}: {e}")
        return ""


def load_local_data(data_dir: Path, personality_id: str) -> str:
    """Load local data files for a personality."""
    personality_dir = data_dir / personality_id
    
    if not personality_dir.exists():
        return ""
    
    texts = []
    for file in personality_dir.glob("*.txt"):
        texts.append(file.read_text(encoding="utf-8"))
    
    return "\n\n".join(texts)


def populate_personality(
    personality: Personality,
    store: PineconeStore,
    data_dir: Path = None,
    download: bool = False,
) -> int:
    """Populate vectors for a single personality."""
    print(f"\n{'='*60}")
    print(f"Processing: {personality.name} ({personality.id})")
    print(f"  Ethics: {personality.ethics}")
    print(f"  Category: {personality.category}")
    print(f"  Sources: {len(personality.sources)}")
    
    all_text = ""
    
    # Try local data first
    if data_dir:
        local_text = load_local_data(data_dir, personality.id)
        if local_text:
            print(f"  Loaded local data: {len(local_text)} chars")
            all_text += local_text + "\n\n"
    
    # Download if requested and sources available
    if download and personality.sources:
        for source in personality.sources:
            if not source.url.startswith("http"):
                print(f"  Skipping non-HTTP source: {source.title}")
                continue
            
            print(f"  Downloading: {source.title}")
            text = download_source(source.url)
            if text:
                all_text += f"\n[Source: {source.title}]\n{text}\n\n"
    
    if not all_text.strip():
        print(f"  No data found for {personality.id}")
        return 0
    
    # Chunk the text
    chunks = chunk_text(all_text, personality)
    print(f"  Created {len(chunks)} chunks")
    
    # Add source metadata
    for i, chunk in enumerate(chunks):
        chunk["source"] = personality.id
        chunk["chunk_id"] = i
    
    # Upsert to Pinecone
    if chunks:
        count = store.upsert_chunks(personality.id, chunks)
        print(f"  Upserted {count} vectors to Pinecone")
        return count
    
    return 0


def main():
    parser = argparse.ArgumentParser(description="Populate Pinecone with personality data")
    parser.add_argument("--personality", "-p", help="Personality ID to populate")
    parser.add_argument("--all", action="store_true", help="Populate all personalities")
    parser.add_argument("--category", "-c", help="Populate all in category")
    parser.add_argument("--data-dir", "-d", type=Path, default=Path("data/raw"), help="Local data directory")
    parser.add_argument("--download", action="store_true", help="Download source texts")
    parser.add_argument("--delete-first", action="store_true", help="Delete existing vectors first")
    
    args = parser.parse_args()
    
    if not args.personality and not args.all and not args.category:
        print("Specify --personality, --all, or --category")
        parser.print_help()
        return 1
    
    # Check Pinecone config
    if not settings.pinecone_api_key:
        print("Error: PINECONE_API_KEY not set in .env")
        return 1
    
    # Initialize
    print("Initializing Pinecone...")
    store = PineconeStore()
    print(f"Connected to index: {store.index_name}")
    
    # Load personalities
    personalities = personality_loader.load_all()
    print(f"Loaded {len(personalities)} personalities")
    
    # Determine which to process
    to_process = []
    
    if args.personality:
        p = personality_loader.get(args.personality)
        if p:
            to_process = [p]
        else:
            print(f"Unknown personality: {args.personality}")
            return 1
    elif args.category:
        to_process = personality_loader.list_by_category(args.category)
    elif args.all:
        to_process = list(personalities.values())
    
    if not to_process:
        print("No personalities to process")
        return 1
    
    # Process
    total = 0
    for personality in to_process:
        if args.delete_first:
            print(f"  Deleting existing vectors for {personality.id}")
            store.delete_personality(personality.id)
        
        count = populate_personality(
            personality,
            store,
            data_dir=args.data_dir,
            download=args.download,
        )
        total += count
    
    print(f"\n{'='*60}")
    print(f"Total vectors upserted: {total}")
    print(f"Index stats: {store.get_stats()}")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
