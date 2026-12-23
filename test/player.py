"""Solo per la prova su GitHub: suona un brano finto, con titolo, artista e copertina, come farebbe un lettore vero."""
import asyncio, math, os, struct, sys, wave

from winrt.runtime import ApartmentType, init_apartment
from winrt.windows.foundation import Uri
from winrt.windows.media import MediaPlaybackType
from winrt.windows.media.core import MediaSource
from winrt.windows.media.playback import MediaPlaybackItem, MediaPlayer
from winrt.windows.storage.streams import DataWriter, InMemoryRandomAccessStream, RandomAccessStreamReference


async def main(cover):
    path = os.path.abspath("prova.wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(22050)
        w.writeframes(b"".join(struct.pack("<h", int(6000 * math.sin(i / 8))) for i in range(22050 * 240)))
    item = MediaPlaybackItem(MediaSource.create_from_uri(Uri("file:///" + path.replace("\\", "/"))))
    p = item.get_display_properties()
    p.type = MediaPlaybackType.MUSIC
    p.music_properties.title = "Brano di prova"
    p.music_properties.artist = "Smart Web Tools"
    try:
        st = InMemoryRandomAccessStream()
        out = DataWriter(st)
        out.write_bytes(open(cover, "rb").read())
        await out.store_async()
        st.seek(0)
        p.thumbnail = RandomAccessStreamReference.create_from_stream(st)
    except Exception as e:
        print("copertina non impostata", repr(e), flush=True)
    item.apply_display_properties(p)
    player = MediaPlayer()
    player.source = item
    player.play()
    for _ in range(200):
        await asyncio.sleep(1)
        print(player.playback_session.playback_state, flush=True)


init_apartment(ApartmentType.MULTI_THREADED)
asyncio.run(main(sys.argv[1]))
