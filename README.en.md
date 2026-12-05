# Practical English-Russian Transcription

[Читать на русском языке](https://github.com/Isyarname/eng-to-ru-transcriber/blob/main/README.md)

A lightweight Python library for quick and deterministic practical transcription of English words using the Russian alphabet.

## Features & Use Cases

Built for instant Cyrillic transcription of English names, usernames, brands, and technical terms (including fast text preprocessing for TTS pipelines):

- **Practical transcription:** adapts pronunciation to Russian orthography rules rather than doing naive letter-by-letter transliteration.
- **100% offline & lightweight:** unlike cloud APIs or neural models, requires no internet, GPU, or slow model loading — its only dependency ([`crispy-ipa`](https://github.com/Isyarname/crispy-ipa)) is pure Python.
- **Fast:** about [10x faster](docs/EXPERIMENTS.md#бенчмарк-с-ru-normalizr) than `ru-normalizr`.
- **Universal custom vocabulary:** override pronunciations for specific names or roots using either Cyrillic or IPA symbols.

*(See [Experiments](https://github.com/Isyarname/eng-to-ru-transcriber/blob/main/docs/EXPERIMENTS.md) for a detailed comparison with other G2P and normalization tools).*

## Limitations

- **Context-free:** The library does not perform Part-of-Speech (POS) tagging or syntactic analysis. For homographs with multiple pronunciations (like *read* or *use*), it will use the first dictionary entry.
- **Not a translator:** It transcribes *sound*, not *meaning*.
- **Not a full-featured text normalizer:** The library focuses strictly on transcribing English words into Cyrillic and does not expand numbers, dates, units of measurement, or abbreviations.

## Installation

Requires Python 3.10 or higher.

```bash
pip install eng-to-ru-transcriber
```

## Usage

### Transcription Styles

The library supports two transcription modes via the `style` parameter:

- **`"default"`** — IPA-based transcription focused on accurate pronunciation.
- **`"yermolovich"`** — transcription grounded in orthography (following D. I. Yermolovich's rules).

```python
from eng_to_ru_transcriber import Transcriber

text = "Hello, URL! Yesterday, my boy read an amazing book about history."

t_default = Transcriber()
print(t_default.transcribe(text))
# → хэлоу, ю-ар-эл! естэрдэй, май бой рэд эн эмэйзинг бук эбаут хистэри.

t_yermolovich = Transcriber(style="yermolovich")
print(t_yermolovich.transcribe(text))
# → хелло, ю-ар-эл! йестердей, май бой ред эн амейзинг бук абаут хистори.
```

*Abbreviations (like URL) are automatically detected and read letter-by-letter in both modes.*

### Custom Vocabulary

```python
from eng_to_ru_transcriber import Transcriber

text = "The dockerizer is dockerizing the docker image."

# Without vocabulary
t1 = Transcriber()
print(t1.transcribe(text))
# → дэ дакэрайзэр из дакэрайзинг дэ дакэр имэдж.

# With vocabulary: teach the library a new root "docker"
t2 = Transcriber(custom_vocabulary={"docker": "докер"})
print(t2.transcribe(text))
# → дэ докерайзэр из докерайзинг дэ докер имэдж.
```

The words `dockerizer` and `dockerizing` are not in the built-in dictionary. However, the [`crispy-ipa`](https://github.com/Isyarname/crispy-ipa) engine automatically splits them into the root `docker` and suffixes (`izer`, `izing`), applying your custom pronunciation to the root and transcription rules to the endings.

## Development & Testing

To check that the library works correctly in your environment, run the built-in example:

```bash
pip install -e .
python examples/basic_usage.py
```
