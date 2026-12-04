/* VMA = file offset + 0x08008000 for every section, stock functions included. */
SECTIONS {
  .x_set_feature 0x08016C88 (NOLOAD) : { *(.x_set_feature) }
  .init          0x08022794 : { *(.init) }
  .init2         0x0802280C : { *(.init2) }
  .press         0x08031020 : { *(.press) }
  /DISCARD/ : { *(.ARM.attributes) *(.comment) }
}
