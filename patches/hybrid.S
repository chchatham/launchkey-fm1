/* Hybrid Launchkey firmware: Neptune build NPF + FM-1 (JIANT FM) controller functions.
 *
 * True base 0x08008000: VMA = file offset + 0x08008000, stock functions included.
 *
 * Which host?  The Neptune app switches the Launchkey to DAW mode; the FM-1 (a plain USB
 * host) never does.  Measured on NPF: the encoder mapping words (0x20008250, ids 0x38-0x3F)
 * read 0x201000cc (class 0x10) without DAW mode and class 0xE5 with it.  Everything FM-1
 * specific below runs only while encoder 1's word has class 0x10, so with the Neptune app
 * connected this code changes nothing and the Neptune path is exactly NPF's.
 *
 * Hook: the stock press-listener stub (file 0x1A6DC, r0 = control id) branches to hyb_press
 * instead of straight to Neptune's btn_press; hyb_press runs the FM-1 part, restores the
 * registers and continues into btn_press.  No byte NPF patches is changed except that stub.
 *
 * Code space: the stock Chord Map index table (file 0x200-0x6600).  The build stubs the three
 * pad callbacks that read it (press 0x1CA34, pressure 0x1CA9C, release 0x1CAD8).  File
 * 0x200-0x203 is still read by the version report, so this code starts at 0x400.
 *
 * State: 0x2000F3B0 (word in the dead 43 01 prompt state block, zero after boot - measured).
 */
    .syntax unified
    .thumb

    .equ  FM1_STATE, 0x2000F3B0     /* byte 0 = init done, byte 1 = bank (0-2) */
    .equ  ENC_WORDS, 0x20008250     /* mapping words of encoders 0x38-0x3F */
    .equ  CLASS_STANDALONE_CC, 0x10
    .equ  PAGE_PTR, 0x20000028      /* -> the layer-0 page buffer (8 pages x 128 bytes; measured 0x20001A54) */

    .section .x_set_feature, "ax"   /* stock set(class, id, &{value, flags}, report), file 0xEC88 */
    .thumb_func
set_feature:
    .section .x_show, "ax"          /* stock show(layer, type), file 0x105C0: as the host bitmap handler calls it */
    .thumb_func
show:
    .section .x_setc, "ax"          /* stock (layer, 0, &element), file 0x106B4: the handler's call after show */
    .thumb_func
set_content:
    .section .x_btn_press, "ax"     /* Neptune ccbtn.S btn_press (address from ccbtn.elf) */
    .thumb_func
btn_press:

    .section .hyb, "ax"

    .global hyb_press
    .thumb_func
hyb_press:                          /* r0 = control id; every press */
    push  {r0, r1, r2, r3, r4, lr}
    bl    fm1_press
    pop   {r0, r1, r2, r3, r4, lr}
    b.w   btn_press

    .global fm1_press
    .thumb_func
fm1_press:                          /* r0 = control id */
    push  {r4, lr}
    mov   r4, r0
    bl    standalone
    beq   0f
    ldr   r1, =FM1_STATE            /* DAW mode (Neptune app, FM-1): nothing, but the status picture is no longer */
    movs  r0, #0                    /* what the screen shows: drawn again at the first press after the host left */
    strb  r0, [r1, #2]
    b     9f
0:  ldr   r1, =FM1_STATE
    ldrb  r0, [r1]
    cbnz  r0, 1f
    movs  r0, #1
    strb  r0, [r1]
    bl    fm1_init
1:  mov   r0, r4
    cmp   r4, #0x22                 /* Up */
    beq   2f
    cmp   r4, #0x23                 /* Down */
    beq   2f
    bl    remap_encoders            /* re-apply: the layout engine rewrites the words */
    b     8f
2:  bl    fm1_bank
8:  bl    fm1_status
9:  pop   {r4, pc}

    .thumb_func
standalone:                         /* Z set if encoder 1 has a stand-alone CC mapping. Uses r0 */
    ldr   r0, =ENC_WORDS
    ldr   r0, [r0]
    ubfx  r0, r0, #16, #8
    cmp   r0, #CLASS_STANDALONE_CC
    bx    lr

    .global fm1_init
    .thumb_func
fm1_init:                           /* device settings the FM-1 needs; the Neptune app sets the same */
    push  {r4, lr}                  /* three. Non-volatile; the store is written only on change */
    movs  r1, #0x64                 /* keys channel = 1 */
    movs  r0, #0
    bl    setf
    movs  r1, #0x6C                 /* pad aftertouch = polyphonic */
    movs  r0, #2
    bl    setf
    movs  r1, #0x6E                 /* MIDI clock out = off */
    movs  r0, #0
    bl    setf
    pop   {r4, pc}

    .thumb_func
setf:                               /* r0 = value, r1 = feature number */
    push  {lr}
    sub   sp, #12
    movs  r3, #0                    /* no report to the host (as the stock defaults routine) */
    str   r0, [sp, #0]              /* value */
    str   r3, [sp, #4]              /* flags = 0: plain set (as stock 0xD9F6) */
    mov   r2, sp
    movs  r0, #0xD0                 /* class: feature controls */
    bl    set_feature
    add   sp, #12
    pop   {pc}

    .global fm1_bank
    .thumb_func
fm1_bank:                           /* r0 = 0x22 (Up: next bank), anything else: previous */
    ldr   r2, =FM1_STATE
    ldrb  r1, [r2, #1]
    cmp   r0, #0x22
    bne   1f
    adds  r1, #1
    cmp   r1, #3
    blo   2f
    movs  r1, #0
    b     2f
1:  subs  r1, #1
    bpl   2f
    movs  r1, #2
2:  strb  r1, [r2, #1]
    /* fall through */

    .global remap_encoders
    .thumb_func
remap_encoders:                     /* leaf: uses r0-r3, r12 */
    ldr   r0, =FM1_STATE
    ldrb  r0, [r0, #1]              /* bank */
    cmp   r0, #2
    bhi   9f                        /* never index past the table */
    adr   r1, bank_ccs
    add.w r1, r1, r0, lsl #3        /* &bank_ccs[bank * 8] */
    ldr   r2, =ENC_WORDS
    movs  r3, #0
1:  ldr.w r0, [r2, r3, lsl #2]
    lsrs  r0, r0, #16               /* valid + class bits */
    uxtb  r12, r0
    cmp   r12, #CLASS_STANDALONE_CC
    bne   2f                        /* not a stand-alone CC mapping: leave this word alone */
    lsls  r0, r0, #16
    ldrb.w r12, [r1, r3]
    orr.w r0, r0, r12
    str.w r0, [r2, r3, lsl #2]
2:  adds  r3, #1
    cmp   r3, #8
    blo   1b
9:  bx    lr

    /* HY5 / HY6 (the user: "the launchkey should really have SOME text no matter what"): with no host drawing the screen,
     * the status picture of the current bank (tools/lkstatus/gen_status.py) copied into the layer-0 page buffer and
     * shown as a host frame is. Only when the bank on screen (state byte 2 = bank + 1) is not the current one. */
    .global fm1_status
    .thumb_func
fm1_status:
    push  {r4, lr}
    ldr   r4, =FM1_STATE
    ldrb  r0, [r4, #1]              /* bank */
    cmp   r0, #2
    bhi   9f
    ldrb  r1, [r4, #2]
    adds  r2, r0, #1
    cmp   r1, r2
    beq   9f                        /* already on the screen */
    ldr   r1, =PAGE_PTR
    ldr   r1, [r1]
    cbz   r1, 9f                    /* no buffer (the stock handler checks the same) */
    strb  r2, [r4, #2]
    ldr   r3, =status_img
    add.w r3, r3, r0, lsl #10
    movs  r2, #0
1:  ldr   r0, [r3, r2]
    str   r0, [r1, r2]
    adds  r2, #4
    cmp.w r2, #1024
    blo   1b
    movs  r0, #0
    movs  r1, #8
    bl    show                      /* resets the layer's content list (measured: HY5 without the next call drew nothing) */
    ldr   r2, =PAGE_PTR + 12        /* the bitmap's element {buffer, 128, 8}, as the stock handler passes it */
    movs  r1, #0
    movs  r0, #0
    bl    set_content               /* adds it and marks the screen dirty */
9:  pop   {r4, pc}

    .align 2
    .ltorg
    .global bank_ccs
bank_ccs:
    /* Bank 0 - ENGINE: CC 16-23 (JIANT E1-E8) */
    .byte 16, 17, 18, 19, 20, 21, 22, 23
    /* Bank 1 - ENV/FILTER: ATK, DEC, SUS, REL, FCUT, FRES, brightness, resonance */
    .byte 73, 75, 105, 72, 102, 103, 71, 74
    /* Bank 2 - FX/MIX: REV, CHORUS, DLY, DIST, LEVEL, PAN, GLIDE, MOD */
    .byte 91, 93, 94, 104, 7, 10, 5, 1

    .align 2
    .global status_img
status_img:                         /* 3 x 1024 B: one picture a bank, the page buffer's layout */
    .incbin "status.bin"
