import os
from cryptography.fernet import Fernet

class EncryptionManager:
    def __init__(self, encryption_key=None):
        if encryption_key is None:
            encryption_key = os.environ.get('ENCRYPTION_KEY')
        
        if not encryption_key:
            raise ValueError("ENCRYPTION_KEY environment variable not set")
        
        self.cipher = Fernet(encryption_key.encode())
    
    def encrypt(self, plaintext):
        if isinstance(plaintext, str):
            plaintext = plaintext.encode()
        return self.cipher.encrypt(plaintext).decode()
    
    def decrypt(self, ciphertext):
        if isinstance(ciphertext, str):
            ciphertext = ciphertext.encode()
        return self.cipher.decrypt(ciphertext).decode()

def generate_encryption_key():
    return Fernet.generate_key().decode()

def encrypt_data(plaintext: str, encryption_key: str) -> str:
    """Encrypt plaintext using the given encryption key."""
    cipher = Fernet(encryption_key.encode())
    if isinstance(plaintext, str):
        plaintext = plaintext.encode()
    return cipher.encrypt(plaintext).decode()

def decrypt_data(ciphertext: str, encryption_key: str) -> str:
    """Decrypt ciphertext using the given encryption key."""
    cipher = Fernet(encryption_key.encode())
    if isinstance(ciphertext, str):
        ciphertext = ciphertext.encode()
    return cipher.decrypt(ciphertext).decode()

if __name__ == "__main__":
    print(f"Generated Encryption Key: {generate_encryption_key()}")
