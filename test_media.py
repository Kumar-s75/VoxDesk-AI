import media,asyncio
def test_resample():
    data=bytes(range(256))*30
    encoder=media.Encoder()
    result=encoder.encode(data[:101])+encoder.encode(data[101:])
    assert result==media.Encoder().encode(data)
    assert len(result)==1280
def test_endpoint():
    u=media.Utterance()
    def send(text,final,end):
        return u.feed(dict(channel={"alternatives":[{"transcript":text}]},is_final=final,speech_final=end))
    assert not send("discard",False,False)
    assert not send("Hello",True,False)
    assert send("world",True,True)=="Hello world"
    assert send("Next",True,True)=="Next"
