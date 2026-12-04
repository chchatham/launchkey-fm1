/* VMA = file offset + 0x08008000. The same addresses as Neptune's ccbtn.ld; daw_pad is Neptune's own (file 0x1A794). */
SECTIONS {
  .x_origval 0x08015E74 (NOLOAD) : { *(.x_origval) }
  .x_ledmode 0x0801BC92 (NOLOAD) : { *(.x_ledmode) }
  .x_dawpad  0x08022794 (NOLOAD) : { *(.x_dawpad) }
  .pat2      0x0802280C : { *(.pat2) }
  .x_ledset  0x0802A612 (NOLOAD) : { *(.x_ledset) }
  /DISCARD/ : { *(.ARM.attributes) *(.comment) }
}
