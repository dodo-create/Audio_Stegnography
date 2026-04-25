import numpy as np

def encode(audio_data, message, alpha=0.1, delay_0=50, delay_1=100):
    """
    Echo hiding encoder:
    - Stores message length in a 32-bit header (LSB of first 32 samples).
    - Splits audio into frames, one frame per bit.
    - Adds faint echoes with delay_0 or delay_1 depending on bit value.
    """

    # Convert message to bits + terminator
    bits = ''.join(format(ord(c), '08b') for c in message) + '00000000'

    # Store message length in 32-bit header
    msg_len = len(message.encode("utf-8"))
    if msg_len >= 2**32:
        raise ValueError("Message too large.")
    header = format(msg_len, "032b")

    payload = audio_data.astype(np.int16).copy()
    for i, b in enumerate(header):
        payload[i] = (payload[i] & ~1) | int(b)

    # Work on remaining samples
    work = payload[32:].astype(np.float32)
    seg_len = len(work) // len(bits)
    if seg_len < max(delay_0, delay_1) + 10:
        raise ValueError("Audio too short for echo hiding.")

    # Embed echoes
    for i, bit in enumerate(bits):
        start, end = i * seg_len, (i + 1) * seg_len
        segment = work[start:end]
        delay = delay_1 if bit == '1' else delay_0

        echo = np.zeros_like(segment)
        echo[delay:] = segment[:-delay] * alpha
        work[start:end] += echo

    payload[32:] = np.clip(work, -32768, 32767).astype(np.int16)
    return payload


def decode(audio_data, delay_0=50, delay_1=100, max_chars=512):
    # Helper function: compute normalized correlation to detect echoes
    def corr(seg, d):
        if len(seg) <= d:  # If segment too short for delay
            return 0.0
        a, b = seg[d:], seg[:-d]  # Shifted and original parts
        denom = (np.linalg.norm(a) * np.linalg.norm(b)) + 1e-9  # Avoid divide by zero
        return float(np.dot(a, b) / denom)  # Return correlation value

    if len(audio_data) <= 32:  # Not enough samples for header
        return ""

    # Read header from first 32 samples (LSBs store message length)
    header_bits = ''.join('1' if (audio_data[i] & 1) else '0' for i in range(32))
    msg_len = int(header_bits, 2)  # Convert binary string to integer
    msg_len = min(msg_len, max_chars)  # Cap length for safety
    bits_needed = (msg_len + 1) * 8  # Message bits + terminator

    # Prepare audio after header
    x = audio_data[32:].astype(np.float32)  # Skip header, convert to float
    seg_len = len(x) // bits_needed  # Segment length per bit
    if seg_len < max(delay_0, delay_1) + 10:  # Ensure segment long enough
        return ""

    # Extract bits by comparing correlation at two delays
    bits = []
    for i in range(bits_needed):
        seg = x[i * seg_len:(i + 1) * seg_len]  # Current frame
        c0, c1 = corr(seg, delay_0), corr(seg, delay_1)  # Correlation values
        if abs(c0 - c1) < 0.02:  # If too close, default to 0
            bits.append('0')
        else:  # Choose stronger correlation
            bits.append('1' if c1 > c0 else '0')

    # Convert bitstream into characters
    out = []
    for i in range(0, len(bits) - 7, 8):  # Process 8 bits at a time
        b = int(''.join(bits[i:i+8]), 2)  # Convert bits to integer
        if b == 0:  # Terminator found
            break
        out.append(chr(b))  # Convert integer to character

    return ''.join(out)  # Return decoded message
