"""Fetch human recordings of the sentences from public speech corpora.

Only files that are missing are downloaded. Licences: app/modules/content/data/audio/CREDITS.md.
"""

import io
import re
import urllib.request
import zipfile
from functools import cache

import numpy as np
import soundfile
from scipy.signal import resample_poly

from app.modules.grading.audio import SAMPLE_RATE, prepare

ARU = "https://datacat.liverpool.ac.uk/681/1/ARU_Speech_Corpus_v1_0.zip"
ARCTIC = "http://www.festvox.org/cmu_arctic/cmu_arctic/cmu_us_{}_arctic/wav/arctic_{}.wav"

LOUDNESS = 0.08  # RMS of every file, so that speakers are equally loud
PEAK = 0.95


def fetch(corpus: str, speaker: str, key: str) -> bytes:
    """Return a trimmed 16 kHz mono 16-bit WAV. `key` is the corpus's name for the sentence."""
    data = {"aru": _aru, "arctic": _arctic}[corpus](speaker, key)
    samples, rate = soundfile.read(io.BytesIO(data))
    if rate != SAMPLE_RATE:
        samples = resample_poly(samples, SAMPLE_RATE, rate)
    samples = prepare(samples).samples.numpy()
    samples = samples * min(LOUDNESS / np.sqrt(np.mean(samples**2)), PEAK / np.abs(samples).max())
    wav = io.BytesIO()
    soundfile.write(wav, samples, SAMPLE_RATE, format="WAV", subtype="PCM_16")
    return wav.getvalue()


def _arctic(speaker: str, key: str) -> bytes:
    with urllib.request.urlopen(ARCTIC.format(speaker, key), timeout=60) as response:
        return response.read()


def _aru(speaker: str, key: str) -> bytes:
    """`key` is "list.sentence" in the Harvard lists."""
    number, sentence = key.split(".")
    name = re.compile(
        rf"ID{speaker}_ARU_.*Standard speech - List {number} - Sentence {sentence} - .*\.wav"
    )
    archive = _aru_archive()
    [match] = [n for n in archive.namelist() if name.fullmatch(n)]
    return archive.read(match)


@cache
def _aru_archive() -> zipfile.ZipFile:
    return zipfile.ZipFile(io.BufferedReader(_RemoteFile(ARU), 1 << 19))


class _RemoteFile(io.RawIOBase):
    """Reads parts of a file over HTTP, to take a few recordings out of a 3 GB archive."""

    def __init__(self, url: str) -> None:
        self._url = url
        self._position = 0
        with self._get(0, 0) as response:
            self._size = int(response.headers["Content-Range"].split("/")[1])

    def _get(self, first: int, last: int):
        request = urllib.request.Request(self._url, headers={"Range": f"bytes={first}-{last}"})
        return urllib.request.urlopen(request, timeout=60)

    def seekable(self) -> bool:
        return True

    def readable(self) -> bool:
        return True

    def tell(self) -> int:
        return self._position

    def seek(self, offset: int, whence: int = io.SEEK_SET) -> int:
        self._position = offset + (0, self._position, self._size)[whence]
        return self._position

    def readinto(self, buffer) -> int:
        last = min(self._size, self._position + len(buffer)) - 1
        if last < self._position:
            return 0
        with self._get(self._position, last) as response:
            data = response.read()
        buffer[: len(data)] = data
        self._position += len(data)
        return len(data)
