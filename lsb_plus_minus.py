import numpy as np
import random
import lsb

def encode(audio_data, message, seed_key=42):
    random.seed(seed_key)
    bits = ''.join(format(ord(i), '08b') for i in message)
    bits += '00000000'
    
    if len(bits) > len(audio_data):
        raise ValueError("Message too large for this audio file.")

    modified_samples = audio_data.copy()
    for i, bit in enumerate(bits):
        current_lsb = modified_samples[i] & 1
        target_bit = int(bit)
        
        if current_lsb != target_bit:
            # Randomly add or subtract 1
            choice = random.choice([-1, 1])
            
            # Boundary checks for 16-bit signed integers
            if modified_samples[i] == 32767:
                modified_samples[i] -= 1
            elif modified_samples[i] == -32768:
                modified_samples[i] += 1
            else:
                modified_samples[i] += choice
                
    return modified_samples

def decode(audio_data, max_chars=4096):
    return lsb.decode(audio_data, max_chars=max_chars)