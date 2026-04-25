import numpy as np

def encode(audio_data, message):
    # Convert message to bits
    bits = ''.join(format(ord(i), '08b') for i in message)
    # Add a null terminator to know where the message ends
    bits += '00000000'
    
    if len(bits) > len(audio_data):
        raise ValueError("Message too large for this audio file.")

    modified_samples = audio_data.copy()
    for i, bit in enumerate(bits):
        # Clear LSB and set it to bit
        modified_samples[i] = (modified_samples[i] & ~1) | int(bit)
        
    return modified_samples

def decode(audio_data, max_chars=4096):
    bits = ''.join('1' if (s & 1) else '0' for s in audio_data)
    out = []
    limit = min(len(bits), (max_chars + 1) * 8)
    for i in range(0, limit, 8):
        b = int(bits[i:i + 8], 2)
        if b == 0:
            break
        out.append(chr(b))
    return ''.join(out)