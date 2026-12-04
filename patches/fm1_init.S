/* FM1 Launchkey firmware patches for JIANT FM control.
 *
 * True base 0x08008000: VMA = file offset + 0x08008000 (also for stock functions:
 * the map's "0xEC88" is a FILE offset, the function is at 0x08016C88).
 *
 * Entry point: fm1_press, called from the stock press-listener stub (file 0x1A6DC,
 * list 0x2000F024) with r0 = control id on every press.
 *   - first press after boot: fm1_init (feature defaults)
 *   - Up (0x22) / Down (0x23): next / previous encoder bank
 *   - every press: re-apply the current bank's CCs to the encoder mapping words
 *     (the stock layout builder rewrites them at boot and on layout changes)
 *
 * Code space (the same dead "43 01" reboot-prompt code the Neptune build reuses; the
 * build script stubs the prompt callbacks at file 0x1A808, 0x1A862, 0x1A8CC, 0x1A974
 * to bx lr exactly as Neptune does — they are registered at boot and must stay valid):
 *   .press @ file 0x29020, max 50 B  (43 01 SysEx handler, disabled)
 *   .init  @ file 0x1A794, max 116 B (ends before the stub at 0x1A808)
 *   .init2 @ file 0x1A80C, max 86 B  (ends before the stub at 0x1A862)
 *
 * State lives in RAM in the dead prompt's state block (0x2000F3AC, 16 bytes): the word
 * at +4 was the prompt's reply context, written only by the disabled 43 01 handler.
 * It is zero after boot (measured on NPF, which has the same stubs).
 *
 * Encoder mapping words: 0x20008170 + 4*id, encoder ids 0x38-0x3F -> 0x20008250.
 * Stand-alone (no DAW mode) they read 0x201000cc and the encoders send absolute
 * CC cc on channel 1 of the MIDI port (measured). Only the low 16 bits (the CC
 * number) are replaced; the class bits are kept.
 */
    .syntax unified
    .thumb

    .equ  FM1_STATE, 0x2000F3B0     /* byte 0 = init done, byte 1 = bank (0-2) */
    .equ  ENC_WORDS, 0x20008250     /* mapping words of encoders 0x38-0x3F */

    /* Stock: set(class, id, &{value, flags}, report). file 0xEC88. */
    .section .x_set_feature, "ax"
    .thumb_func
set_feature:

    /* ================================================================
     * file 0x29020, max 50 bytes
     * ================================================================ */
    .section .press, "ax"

    .thumb_func
h43_disabled:                       /* SysEx chain entry: was the 43 01 handler */
    movs  r0, #0
    bx    lr

    .global fm1_press
    .thumb_func
fm1_press:                          /* r0 = control id */
    push  {r4, lr}
    mov   r4, r0
    ldr   r1, =FM1_STATE
    ldrb  r0, [r1]
    cbnz  r0, 1f
    movs  r0, #1
    strb  r0, [r1]
    bl    fm1_init
1:  mov   r0, r4
    cmp   r4, #0x22
    beq   2f
    cmp   r4, #0x23
    beq   2f
    bl    remap_encoders
    pop   {r4, pc}
2:  bl    fm1_bank
    pop   {r4, pc}
    .ltorg

    /* ================================================================
     * file 0x1A794, max 116 bytes
     * ================================================================ */
    .section .init, "ax"

    .global fm1_init
    .thumb_func
fm1_init:                           /* device settings the FM-1 needs (non-volatile; */
    push  {r4, lr}                  /* the store is only written when a value changes) */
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
    movs  r3, #0                    /* r3 = 0: no report to the host (as the stock defaults routine) */
    str   r0, [sp, #0]              /* value */
    str   r3, [sp, #4]              /* flags = 0: plain set (as stock 0xD9F6) */
    mov   r2, sp
    movs  r0, #0xD0                 /* class: feature controls */
    bl    set_feature
    add   sp, #12
    pop   {pc}

    .global fm1_bank
    .thumb_func
fm1_bank:                           /* r0 = 0x22 (Up: next bank) or 0x23 (Down: previous) */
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
    b.w   remap_encoders
    .ltorg

    /* ================================================================
     * file 0x1A80C, max 86 bytes
     * ================================================================ */
    .section .init2, "ax"

    .global remap_encoders
    .thumb_func
remap_encoders:                     /* leaf: uses r0-r3, r12 only */
    ldr   r0, =FM1_STATE
    ldrb  r0, [r0, #1]              /* bank */
    cmp   r0, #2
    bhi   9f                        /* never index past the table */
    adr   r1, bank_ccs
    add.w r1, r1, r0, lsl #3        /* &bank_ccs[bank * 8] */
    ldr   r2, =ENC_WORDS
    movs  r3, #0
1:  ldr.w r0, [r2, r3, lsl #2]
    lsrs  r0, r0, #16
    beq   2f                        /* no host mapping for this encoder: leave it */
    lsls  r0, r0, #16               /* keep valid + class bits */
    ldrb.w r12, [r1, r3]
    orr.w r0, r0, r12
    str.w r0, [r2, r3, lsl #2]
2:  adds  r3, #1
    cmp   r3, #8
    blo   1b
9:  bx    lr
    .align 2
    .ltorg
    .global bank_ccs
bank_ccs:
    /* Bank 0 — ENGINE: CC 16-23 (JIANT E1-E8) */
    .byte 16, 17, 18, 19, 20, 21, 22, 23
    /* Bank 1 — ENV/FILTER: ATK, DEC, SUS, REL, FCUT, FRES, brightness, resonance */
    .byte 73, 75, 105, 72, 102, 103, 71, 74
    /* Bank 2 — FX/MIX: REV, CHORUS, DLY, DIST, LEVEL, PAN, GLIDE, MOD */
    .byte 91, 93, 94, 104, 7, 10, 5, 1
