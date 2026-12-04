/* VMA = file offset + 0x08008000. btn_press comes from Neptune's ccbtn.elf (see build.sh). */
SECTIONS {
  .hyb           0x08008400 : { *(.hyb) }
  .x_set_feature 0x08016C88 (NOLOAD) : { *(.x_set_feature) }
  .x_show        0x080185C0 (NOLOAD) : { *(.x_show) }
  .x_setc        0x080186B4 (NOLOAD) : { *(.x_setc) }
  .x_btn_press   BTN_PRESS  (NOLOAD) : { *(.x_btn_press) }
  /DISCARD/ : { *(.ARM.attributes) *(.comment) }
}
