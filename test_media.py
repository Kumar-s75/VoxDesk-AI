import media,asyncio
def test_resample():
    data=bytes(range(256))*30
    encoder=media.Encoder()
    result=encoder.encode(data[:101])+encoder.encode(data[101:])
    assert result==media.Encoder().encode(data)
    assert len(result)==1280
