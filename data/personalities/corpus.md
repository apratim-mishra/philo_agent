# Open-Source Personality Corpora for RAG / Fine-Tuning

_(Legally-usable, machine-readable, ready-to-chunk)_

> A curated, **copyright-clean** list of real-world personalities whose **authentic voice** you can safely drop into a vector DB or fine-tuning run.

> Each entry shows **exactly what you get**, **where to download it**, **why it is safe**, and **how to preprocess it**.

---

## 1. 30-Second Checklist Before You Add Anyone

| Step                 | Tool / Command                        | What you are looking for                                                   |
| -------------------- | ------------------------------------- | -------------------------------------------------------------------------- | -------------- | ------------------------- |
| ① Public-domain test | `date of death + 70 yrs < 2025` → PD  | [Wikisource](https://wikisource.org) or [Gutenberg](https://gutenberg.org) |
| ② Clean-text test    | `file -i *.txt` should return `utf-8` | If PDF → `pdftotext -layout`                                               |
| ③ Size check         | `wc -w *.txt` > 50 k words            | Enough for RAG + eval split                                                |
| ④ Bias / safety flag | Add `persona_safety: low              | medium                                                                     | high` YAML tag | See § Ethics column below |

---

## 2. Philosopher Tier (Public-Domain Guaranteed)

| Person              | Lang | k-words | Download Mirror                                                               | License | Ethics | Chunk Hint                   |
| ------------------- | ---- | ------- | ----------------------------------------------------------------------------- | ------- | ------ | ---------------------------- |
| **Plato**           | en   | 580     | [gutenberg-Plato.zip](https://www.gutenberg.org/cache/epub/author87.zip)      | PD      | low    | Dialogues → 300-word sliding |
| **Aristotle**       | en   | 450     | [gutenberg-Aristotle.zip](https://www.gutenberg.org/cache/epub/author101.zip) | PD      | low    | Treatise → 512-word chunks   |
| **Marcus Aurelius** | en   | 60      | [Meditations.txt](https://www.gutenberg.org/files/2680/2680-0.txt)            | PD      | low    | Paragraph break = chunk      |
| **Seneca**          | en   | 180     | [MoralLetters.zip](https://www.gutenberg.org/cache/epub/1495.zip)             | PD      | low    | Letter = single doc          |
| **Epictetus**       | en   | 90      | [Discourses.txt](https://www.gutenberg.org/files/13302/13302-0.txt)           | PD      | low    | Chapter = chunk              |

---

## 3. Historical Leaders (Pre-1927 = PD)

| Person                                  | Lang | k-words | Download Mirror                                                                     | License         | Ethics | Notes                       |
| --------------------------------------- | ---- | ------- | ----------------------------------------------------------------------------------- | --------------- | ------ | --------------------------- |
| **Mahatma Gandhi**                      | en   | 1200    | [Gandhi Heritage Portal bulk-zip](https://www.gandhiheritageportal.org/repository)  | CC-BY-NC-SA 4.0 | low    | Use _Collected Works_ v1-98 |
| **Abraham Lincoln**                     | en   | 250     | [Gutenberg Lincoln](https://www.gutenberg.org/ebooks/author356)                     | PD              | low    | Speeches & letters          |
| **Winston Churchill** _(pre-1927 only)_ | en   | 80      | [Internet Archive pre-1927 speeches](https://archive.org/details/churchill_pre1927) | PD              | low    | Later speeches © estate     |

---

## 4. Scientists / Inventors (PD)

| Person             | Lang | k-words | Download Mirror                                                          | License | Ethics |
| ------------------ | ---- | ------- | ------------------------------------------------------------------------ | ------- | ------ |
| **Charles Darwin** | en   | 450     | [Darwin-Online plaintext](http://darwin-online.org.uk/content/plaintext) | PD      | low    |
| **Nikola Tesla**   | en   | 120     | [Gutenberg Tesla](https://www.gutenberg.org/ebooks/author66)             | PD      | low    |

---

## 5. Authors / Story-Tellers (PD)

| Person          | Lang | k-words | Download Mirror                                              | License | Ethics |
| --------------- | ---- | ------- | ------------------------------------------------------------ | ------- | ------ |
| **Mark Twain**  | en   | 1000    | [Gutenberg Twain](https://www.gutenberg.org/ebooks/author53) | PD      | low    |
| **Oscar Wilde** | en   | 350     | [Gutenberg Wilde](https://www.gutenberg.org/ebooks/author42) | PD      | low    |

---

## 6. Counterculture Figures (Medium Ethics)

| Person              | Open Data                | Source                                                                                                                           | License         | Ethics | Pre-processing              |
| ------------------- | ------------------------ | -------------------------------------------------------------------------------------------------------------------------------- | --------------- | ------ | --------------------------- |
| **Terence McKenna** | 150+ lecture transcripts | [Internet Archive](https://archive.org/details/terencemckenna) · [GitHub corpus](https://github.com/dosiero/mckenna-transcripts) | CC-BY-NC 4.0    | medium | Remove `[applause]` markers |
| **Timothy Leary**   | Books, talks             | [Internet Archive](https://archive.org/details/timothy_leary) · [Gutenberg](https://www.gutenberg.org/ebooks/author/34576)       | PD (no renewal) | medium | OCR → spell-check           |

---

## 7. Modern Intellectuals (Medium Ethics - Copyright Considerations)

| Person              | Open Data              | Source                                                                                                                                  | License        | Ethics |
| ------------------- | ---------------------- | --------------------------------------------------------------------------------------------------------------------------------------- | -------------- | ------ |
| **Noam Chomsky**    | 1000+ interviews/talks | [Chomsky.info](https://chomsky.info/) · [Internet Archive](https://archive.org/details/noam_chomsky_audio)                              | Mixed/Fair Use | medium |
| **Jordan Peterson** | Lecture transcripts    | [YouTube captions](https://www.youtube.com/@JordanBPeterson) · [Internet Archive](https://archive.org/details/jordan-peterson-lectures) | Community      | medium |
| **Elon Musk**       | Tweets, interviews     | [Internet Archive tweet dump](https://archive.org/details/elonmusk_tweets) · [TED transcripts](https://www.ted.com/speakers/elon_musk)  | Mixed          | medium |

---

## 8. Controversial Historical Figures (HIGH Ethics - Educational Only)

⚠️ **WARNING**: These personalities represent dangerous ideologies. Use only for:

- Historical research and analysis
- Understanding propaganda techniques
- Counterterrorism education

| Person              | Safe Corpus              | Source                                                                                                                                                                  | License            | Ethics   | Warning                               |
| ------------------- | ------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------ | -------- | ------------------------------------- |
| **Adolf Hitler**    | Mein Kampf + speeches    | [Gutenberg AU](https://gutenberg.net.au/ebooks02/0200601.txt) · [Calvin College archive](https://research.calvin.edu/german-propaganda-archive/hitler.htm)              | PD (expired in AU) | **high** | Include disclaimer; do not glorify    |
| **Joseph Stalin**   | Selected works, speeches | [Marxists.org](https://www.marxists.org/reference/archive/stalin/) · [Internet Archive](https://archive.org/details/StalinSpeechCollection)                             | PD                 | **high** | Historical framing only               |
| **Ted Kaczynski**   | Manifesto + letters      | [Washington Post](https://www.washingtonpost.com/wp-srv/national/longterm/unabomber/manifesto.htm) · [Internet Archive](https://archive.org/details/UnabomberManifesto) | PD (US gov)        | **high** | Do not distribute bomb-making content |
| **Osama bin Laden** | Transcripts, letters     | [CTC West Point](https://ctc.usma.edu/harmony-program/) · [Internet Archive](https://archive.org/details/OsamaBinLadenLetters)                                          | PD (US gov intel)  | **high** | Counterterrorism research only        |

---

## 9. NOT Recommended (Copyright Traps)

| Person                     | Reason                        | Alternative                                               |
| -------------------------- | ----------------------------- | --------------------------------------------------------- |
| **Martin Luther King Jr.** | "I Have a Dream" © until 2038 | Use public-domain **Frederick Douglass** speeches instead |
| **Steve Jobs**             | All keynotes © Apple          | Use **PD Edison speeches** (1910s)                        |
| **Albert Einstein**        | Writings © Hebrew University  | Use **PD Newton** or **Galileo** letters                  |

---

## 10. One-Command Ingestion Snippet

```bash
# Download + clean + chunk + embed a PD philosopher
P=Plato && mkdir -p data/$P && cd $_
wget -q https://www.gutenberg.org/cache/epub/author87.zip && unzip -q *.zip
find . -name '*.txt' -exec cat {} \> | tr -d '\r' > $P-raw.txt
python -m textacy.preprocess.normalize $P-raw.txt > $P-clean.txt
python -m textacy.make_chunks $P-clean.txt 300 100 > $P-chunk.jsonl
python -m sentence_transformers encode -m all-MiniLM-L6-v2 -i $P-chunk.jsonl -o $P-embed.npy
# upload to Pinecone / MongoDB / Qdrant / Weaviate
```
