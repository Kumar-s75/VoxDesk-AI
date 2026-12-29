import audioop
class Encoder:
    def __init__(self):
        self.state=None
        self.tail=b""
    def encode(self,chunk):
        chunk=self.tail+chunk
        n=len(chunk)//2*2
        self.tail=chunk[n:]
        pcm,self.state=audioop.ratecv(chunk[:n],2,1,24000,8000,self.state)
        return audioop.lin2ulaw(pcm,2)
import base64
def frame(stream,data):
    return {"event":"media","streamSid":stream,"media":{"payload":base64.b64encode(data).decode()}}
