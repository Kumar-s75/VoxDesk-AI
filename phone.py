from twilio.request_validator import RequestValidator
from config import PUBLIC,env
def valid(path,params,signature):
    secret=env("TWILIO_AUTH_TOKEN")
    return bool(secret and PUBLIC.startswith("https://") and signature and RequestValidator(secret).validate(PUBLIC+path,params,signature))
