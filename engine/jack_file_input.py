"""Feed a local audio file to an isolated JACK server (no system playback).

Decode once, then copy preallocated float PCM in the JACK process callback.
The recorder controls the start via a gate file; no signal is sent before that.
"""
import argparse
import array
import ctypes as C
import ctypes.util
from pathlib import Path
import subprocess
import time

RATE = 48000
NAME = 'ixiShellInput'


def decode(path):
    data = array.array('f')
    data.frombytes(subprocess.check_output([
        'ffmpeg', '-v', 'error', '-i', str(path), '-map', '0:a:0',
        '-ac', '2', '-ar', str(RATE), '-f', 'f32le', '-']))
    if len(data) < RATE * 2:
        raise ValueError('Input audio must be at least one second long.')
    return data[::2], data[1::2]


def best_start(left, right, seconds=12):
    """Choose the strongest contiguous window, avoiding long leading silence."""
    n = min(len(left), len(right))
    energies = [
        sum(x*x for x in left[i:i+RATE]) + sum(x*x for x in right[i:i+RATE])
        for i in range(0, n, RATE)
    ]
    count = min(seconds, max(1, n//RATE))
    return max(range(max(1, n//RATE-count+1)),
               key=lambda i: sum(energies[i:i+count])) * RATE


def block_parts(position, frames, start, end):
    """Yield source index, destination index, count, wrapping to start."""
    dest = 0
    while dest < frames:
        count = min(frames-dest, end-position)
        yield position, dest, count
        dest += count
        position += count
        if position == end:
            position = start


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('audio', type=Path)
    p.add_argument('gate', type=Path)
    p.add_argument('--start', type=float)
    a = p.parse_args()
    left, right = decode(a.audio)
    n = len(left)
    start = best_start(left, right) if a.start is None else round(a.start*RATE)
    if not 0 <= start <= n-RATE:
        p.error('Audio start must leave at least one second of input.')
    data = [(C.c_float*n).from_buffer(x) for x in (left,right)]
    addresses = [C.addressof(x) for x in data]
    lib = C.CDLL(ctypes.util.find_library('jack') or 'libjack.so.0')
    def bind(name, result, *args):
        f = getattr(lib,name); f.restype=result; f.argtypes=args; return f
    ptr=C.c_void_p
    status=C.c_uint()
    open_client=bind('jack_client_open',ptr,C.c_char_p,C.c_uint,C.POINTER(C.c_uint))
    close=bind('jack_client_close',C.c_int,ptr)
    register=bind('jack_port_register',ptr,ptr,C.c_char_p,C.c_char_p,C.c_ulong,C.c_ulong)
    get_buffer=bind('jack_port_get_buffer',ptr,ptr,C.c_uint)
    rate=bind('jack_get_sample_rate',C.c_uint,ptr)
    activate=bind('jack_activate',C.c_int,ptr)
    callback_type=C.CFUNCTYPE(C.c_int,C.c_uint,ptr)
    set_process=bind('jack_set_process_callback',C.c_int,ptr,callback_type,ptr)
    client=open_client(NAME.encode(),1,C.byref(status))  # JackNoStartServer
    if not client:
        raise RuntimeError(f'Cannot connect to recorder JACK server: {status.value}')
    try:
        if rate(client)!=RATE:
            raise RuntimeError('Expected recorder JACK server at 48000 Hz.')
        ports=[register(client,s,b'32 bit float mono audio',2,0) for s in (b'left',b'right')]
        if not all(ports):
            raise RuntimeError('Could not register JACK file output ports.')
        playing=False
        position=start
        @callback_type
        def process(frames,_):
            nonlocal position
            buffers=[get_buffer(port,frames) for port in ports]
            if not playing:
                for buffer in buffers:C.memset(buffer,0,frames*4)
                return 0
            for src,dst,count in block_parts(position,frames,start,n):
                for buffer,address in zip(buffers,addresses):
                    C.memmove(buffer+dst*4,address+src*4,count*4)
            position=start+(position-start+frames)%(n-start)
            return 0
        if set_process(client,process,None) or activate(client):
            raise RuntimeError('Cannot activate JACK file player.')
        print(f'JACK file input ready; starts at {start/RATE:.3f}s',flush=True)
        while True:
            playing=a.gate.exists()
            time.sleep(.025)
    finally:
        close(client)

if __name__=='__main__':
    main()
