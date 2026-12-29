from twilio.request_validator import RequestValidator
from config import PUBLIC,env
def valid(path,params,signature):
    secret=env("TWILIO_AUTH_TOKEN")
    return bool(secret and PUBLIC.startswith("https://") and signature and RequestValidator(secret).validate(PUBLIC+path,params,signature))
from twilio.twiml.voice_response import VoiceResponse,Connect
def twiml(tenant,direction):
    r=VoiceResponse()
    r.say("Hello. I am an AI assistant. This call is transcribed. Hang up if you do not wish to continue. How can I help?")
    connect=Connect()
    stream=connect.stream(url=PUBLIC.replace("https://","wss://")+"/media")
    stream.parameter(name="tenant",value=tenant)
    stream.parameter(name="direction",value=direction)
    r.append(connect)
    return str(r)
def allowed(number):
    return bool(number and number in env("TEST_NUMBERS","").split(","))
