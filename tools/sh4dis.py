"""1ST_READ.BIN SH-4 역어셈블러(capstone). 파일 오프셋 기준. 로드 베이스 0x8C010000."""
import sys, struct, capstone

BASE = 0x8C010000
path = sys.argv[3] if len(sys.argv) > 3 else "work/orig/1ST_READ.BIN"
start = int(sys.argv[1], 16)
n = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x100
d = open(path, "rb").read()
md = capstone.Cs(capstone.CS_ARCH_SH, capstone.CS_MODE_SH4A | capstone.CS_MODE_LITTLE_ENDIAN)

def lit(addr):
    off = addr - BASE
    if 0 <= off < len(d) - 3:
        return struct.unpack_from("<I", d, off)[0]
    return None

pc = start
end = start + n
while pc < end:
    got = False
    for ins in md.disasm(d[pc:end], BASE + pc, count=1):
        extra = ""
        if "mov.l 0x" in ins.op_str:
            a = int(ins.op_str.split("0x")[1].split(",")[0].split()[0], 16)
            v = lit(a)
            if v is not None:
                extra = "   ; = %08X" % v
                if BASE <= v < BASE + len(d):
                    extra += " (파일 %06X)" % (v - BASE)
        print("%06X %08X  %-10s %-8s %s%s" % (pc, BASE + pc, ins.bytes.hex(), ins.mnemonic, ins.op_str, extra))
        pc += ins.size
        got = True
    if not got:
        print("%06X %08X  %-10s .word" % (pc, BASE + pc, d[pc:pc+2].hex()))
        pc += 2
