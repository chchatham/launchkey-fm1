/* Launchkey Mini MK4, hybrid build HY3: the pressure rainbow of a held DAW-layout pad, continuous.
 *
 * Neptune's pad_value (ccbtn.S, file 0x1A80C) painted one of seven colours (pressure * 7 >> 16). This one, in the
 * same place, runs the hue through red, yellow, green, blue and magenta to white (HY4; the user: white above the
 * top of the scale) in 1280 steps of the 16-bit pressure: every step of the 7-bit aftertouch has a colour of its own. Red at the lightest touch, as pad_at's red at
 * the press. Pressure 0, or release (pad_release): the host's colour again, as before.
 *
 *   p5 = pressure * 5            segment = p5 >> 16 (0 .. 4), f = bits 8 .. 15 of p5 (0 .. 255)
 *   0  red -> yellow             FF, f, 00
 *   1  yellow -> green           FF - f, FF, 00
 *   2  green -> blue             00, FF - f, f
 *   3  blue -> magenta           f, 00, FF
 *   4  magenta -> white          FF, f, FF
 *
 * Linked against the stock functions and Neptune's daw_pad exactly as ccbtn.S is (true base 0x08008000).
 * Max 86 bytes: file 0x1A80C .. 0x1A861 (the stub at 0x1A862 stays).
 */
    .syntax unified
    .thumb
    .section .x_dawpad, "ax"
    .thumb_func
    .global daw_pad
daw_pad:                              /* Neptune's: r0 = id; Z set if it is a DAW-layout pad. Clobbers r2, r3 */
    .section .x_ledset, "ax"
    .thumb_func
led_set:                              /* (id, 0xRRGGBB) */
    .section .x_ledmode, "ax"
    .thumb_func
led_mode:                             /* (id, 3): the host's colour */
    .section .x_origval, "ax"
    .thumb_func
orig_value:                           /* the stock pressure listener (generates the aftertouch) */

    .section .pat2, "ax"
    .global pad_value
    .thumb_func
pad_value:                            /* pressure listener: r0 = id, r1 = 16-bit pressure */
    cmp   r0, #0x10
    bhs   8f
    push  {r4, r5, r6, lr}
    mov   r4, r1
    mov   r5, r0
    bl    daw_pad
    bne   7f
    cbz   r4, 6f
    add.w r1, r4, r4, lsl #2          /* p5 */
    lsrs  r2, r1, #16                 /* segment 0 .. 4 */
    ubfx  r3, r1, #8, #8              /* f */
    adr   r1, segs
    ldrb  r2, [r1, r2]                /* the segment's recipe: 2 bits a channel, R first, then a stop bit */
    movs  r1, #0
4:  lsls  r1, r1, #8
    lsrs  r2, r2, #1                  /* bit 0: FF */
    it    cs
    eorcs r1, r1, #0xFF
    lsrs  r2, r2, #1                  /* bit 1: f (both: FF - f) */
    it    cs
    eorcs r1, r3
    cmp   r2, #1                      /* only the stop bit left: three channels done */
    bne   4b
5:  bl    led_set                     /* (r0 is still the id) */
    b     7f
6:  movs  r1, #3
    bl    led_mode
7:  mov   r0, r5
    mov   r1, r4
    pop.w {r4, r5, r6, lr}
8:  b.w   orig_value                  /* always chain: the stock listener generates the aftertouch */
    nop                               /* segs on a word boundary for adr, with no .align: that would pad the section's end past the slot */
segs:                                 /* channel code: 0 = 00, 1 = FF, 2 = f, 3 = FF - f; R | G << 2 | B << 4 | 0x40 */
    .byte 0x49, 0x47, 0x6C, 0x52, 0x59
