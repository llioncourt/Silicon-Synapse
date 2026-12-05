# LLVM 19 object emission through the C ABI, for installations lacking llc.
import ctypes as C, ctypes.util, sys
L=C.CDLL(ctypes.util.find_library('LLVM-19') or 'libLLVM-19.so')
P=C.c_void_p; S=C.c_char_p; I=C.c_int

def fn(name,ret,*args):
 f=getattr(L,name); f.restype=ret; f.argtypes=args; return f
for n in ('TargetInfo','Target','TargetMC','AsmPrinter'):
 fn('LLVMInitializeM68k'+n,None)()
err=S(); target=P(); buf=P(); mod=P()
ctx=fn('LLVMContextCreate',P)()
assert not fn('LLVMCreateMemoryBufferWithContentsOfFile',I,S,C.POINTER(P),C.POINTER(S))(sys.argv[1].encode(),C.byref(buf),C.byref(err)),err.value
assert not fn('LLVMParseIRInContext',I,P,P,C.POINTER(P),C.POINTER(S))(ctx,buf,C.byref(mod),C.byref(err)),err.value
triple=b'm68k-unknown-none-elf'
assert not fn('LLVMGetTargetFromTriple',I,S,C.POINTER(P),C.POINTER(S))(triple,C.byref(target),C.byref(err)),err.value
tm=fn('LLVMCreateTargetMachine',P,P,S,S,S,I,I,I)(target,triple,b'M68000',b'',2,1,1)
assert tm
assert not fn('LLVMTargetMachineEmitToFile',I,P,P,S,I,C.POINTER(S))(tm,mod,sys.argv[2].encode(),1,C.byref(err)),err.value
