from twilio.request_validator import RequestValidator
from config import PUBLIC, env


def valid(path, params, signature):
    secret = env("TWILIO_AUTH_TOKEN")
    return bool(
        secret
        and PUBLIC.startswith("https://")
        and signature
        and RequestValidator(secret).validate(PUBLIC + path, params, signature)
    )


from twilio.twiml.voice_response import VoiceResponse, Connect


def twiml(tenant, direction):
    r = VoiceResponse()
    r.say(
        "Hello. I am an AI assistant. This call is transcribed. Hang up if you do not wish to continue. How can I help?"
    )
    connect = Connect()
    stream = connect.stream(url=PUBLIC.replace("https://", "wss://") + "/media")
    stream.parameter(name="tenant", value=tenant)
    stream.parameter(name="direction", value=direction)
    r.append(connect)
    r.say("The AI session has ended. Please call back later.")
    return str(r)


def allowed(number):
    return bool(number and number in env("TEST_NUMBERS", "").split(","))


from twilio.rest import Client


def dial(biz, number):
    if not allowed(number) or not biz["phone"] or not PUBLIC:
        raise ValueError("Check outbound configuration")
    client = Client(env("TWILIO_ACCOUNT_SID"), env("TWILIO_AUTH_TOKEN"))
    return client.calls.create(
        to=number,
        from_=biz["phone"],
        url=PUBLIC + "/voice/outbound",
        timeout=20,
        time_limit=300,
    ).sid
