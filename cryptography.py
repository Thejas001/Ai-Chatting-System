from Crypto.Cipher import AES
from Crypto.PublicKey import RSA
import ecies
from Crypto.Random import get_random_bytes
from pickle import loads, dump, dumps
from io import BytesIO

def generate_keys():
    key = RSA.generate(2048)
    private = key.export_key()
    public = key.public_key().export_key()
    return private, public


def encrypt_key(key, public):
    public = bytes.fromhex(public)
    return ecies.encrypt(public, key)


def decrypt_key(key, private):
    private = bytes.fromhex(private)
    return ecies.decrypt(private, key)


def encrypt(data, key):
    data = data.encode()
    nonce = get_random_bytes(16)
    key = key.encode()
    cipher = AES.new(key, AES.MODE_EAX, nonce=nonce)
    encdata, tag = cipher.encrypt_and_digest(data)
    return dumps([nonce, encdata, tag])

def decrypt(data, key):
    key = key.encode()
    nonce, encdata, tag = loads(data)
    cipher = AES.new(key, AES.MODE_EAX, nonce=nonce)
    decdata = cipher.decrypt_and_verify(encdata, tag)
    return decdata.decode()