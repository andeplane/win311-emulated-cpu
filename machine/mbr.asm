; Chain-load the active FAT partition on the first hard disk via BIOS LBA.
bits 16
org 0x600
    cli
    xor ax,ax
    mov ds,ax
    mov es,ax
    mov ss,ax
    mov sp,0x7c00
    cld
    mov si,sp
    mov di,0x600
    mov cx,256
    rep movsw
    jmp 0:relocated
relocated:
    sti
    mov si,partition
    mov eax,[si+8]
    mov [packet+8],eax
    mov si,packet
    mov ah,0x42
    int 0x13
    jc failed
    mov si,partition
    jmp 0:0x7c00
failed:
    int 0x18
align 4
packet: db 16,0
    dw 1,0x7c00,0
    dq 0
times 446-($-$$) db 0
partition: db 0x80,1,1,0,0x06,15,63,64
    dd 63,65*16*63-63
times 510-($-$$) db 0
dw 0xaa55
