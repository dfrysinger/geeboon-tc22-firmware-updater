"""Boot sector and FAT metadata from the verified TC22 Windows transfers.

The compressed fixture contains only LBA 0 and six metadata writes each for
BIN and GBN. It contains no firmware payloads or USB captures.
"""

import base64
import zlib

from geeboon_replay_image import IMAGE_SIZE, SECTOR, SEQUENCE

_FIXTURE = (
    "eNrt3M1rE0EcxvFnN1IjUoKIioi4IiKlJLp9UQ+C3U1jm7ZJoLtKeyh90fiCxtq0omIpuXjoTTxb6EVK"
    "/wgh/4hQvHrx2Fv8bSLqoSdPNn4/S3YzM8zMJgQmDwP77db7UjRaiYZz15Q+4io5tN+r22qpLS011Pf"
    "50xe3XPHKQangmTtB7F+3qwAAwCE0XQhGZ20lj2diT5Mfw+JEcULaCpNzYqxQCCuVctb+JKR/99oKP"
    "9zsvAs9FfVcD7WsjOp11bSoNT2xoqxaciK90apVVZP2mjzds7ZnemltNauMZqO4UNrw7RZOq/rq7ebc"
    "5pz02q6p9vj5KQUqa0w5619bspGTUVumc3Z9TaugKXtZe6DI3syrZJ1kN1aWM668BjRkldYetwsDVv"
    "CtPadBjecHhubjDT8slj29m17vzB+tJ2cAAAAAAMj/3Z7/e+zD9/ADAQAAAAB0hX3L0N+TIH20oWPb"
    "Ot5U754lZeeE55wccU4tOGcaztlt51zTOb/nXJB70XMvjbiXF9wrDbdv2+1vutk996pSvpcaHEkNL6"
    "RuNFKtDN8rAACs/wAA4F/C/v9B+/9fV6vs/wMAAAAAyP/kfwAAAAAAyP9/l//7V3Y6+bu+8yv/5/RIS"
    "+2hMgpaf/iZ/5MQ7yur+0n7sup2VK2wZh2qeiBnySZbtIqnSXvW6h9bfTKzrJOvcCrIT2Y3/LHQ8n/"
    "8Yrcz/8ouz/8DAAAAAJD//4f83yNV2P8HAAAAAHQHnv8DAADrP+s/AADdj/3/g/b/77L/DwAAAAAg/"
    "5P/AQAAAAA4VH4A8C5iIA=="
)


def _load():
    data = zlib.decompress(base64.b64decode(_FIXTURE))
    writes = SEQUENCE[:4] + SEQUENCE[-2:]
    if len(data) != SECTOR + 2 * sum(length for _, length in writes):
        raise ValueError("invalid embedded Geeboon metadata length")
    offset = SECTOR
    plans = [[], []]
    for plan in plans:
        for lba, length in writes:
            plan.append((lba, data[offset:offset + length]))
            offset += length
    return data[:SECTOR], *plans


BOOT, BIN_METADATA, GBN_METADATA = _load()
CLEAN_FAT = BIN_METADATA[2][1][:4].ljust(SECTOR, b"\0")


def clean_image():
    """Create a synthetic clean volume for offline tests, never for flashing."""
    image = bytearray(IMAGE_SIZE)
    image[:SECTOR] = BOOT
    image[2 * SECTOR:3 * SECTOR] = CLEAN_FAT
    image[28 * SECTOR:28 * SECTOR + 64] = BIN_METADATA[0][1][:64]
    return bytes(image)
