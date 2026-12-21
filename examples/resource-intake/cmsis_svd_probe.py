"""Bounded cmsis-svd 0.6 check: one self-authored SVD, not a vendor device file."""

import importlib.metadata
import tempfile
from pathlib import Path

EXPECTED = "0.6"
BASE = 0x40020000
DEVICE_RESET = 0xA5A5A5A5

SVD = """\
<?xml version="1.0" encoding="utf-8"?>
<device schemaVersion="1.1" xmlns:xs="http://www.w3.org/2001/XMLSchema-instance" xs:noNamespaceSchemaLocation="CMSIS-SVD.xsd">
  <vendor>PROBE</vendor>
  <vendorID>PRB</vendorID>
  <name>PROBE</name>
  <series>PROBE</series>
  <version>1.0</version>
  <description>Self-authored probe device</description>
  <licenseText>CC0</licenseText>
  <cpu>
    <name>CM3</name>
    <revision>r1p0</revision>
    <endian>little</endian>
    <mpuPresent>false</mpuPresent>
    <fpuPresent>false</fpuPresent>
    <nvicPrioBits>3</nvicPrioBits>
    <vendorSystickConfig>false</vendorSystickConfig>
  </cpu>
  <addressUnitBits>8</addressUnitBits>
  <width>32</width>
  <size>32</size>
  <resetValue>0xA5A5A5A5</resetValue>
  <resetMask>0xFFFFFFFF</resetMask>
  <peripherals>
    <peripheral>
      <name>GPIOA</name>
      <description>Probe GPIO</description>
      <baseAddress>0x40020000</baseAddress>
      <registers>
        <register>
          <name>MODER</name>
          <description>Mode</description>
          <addressOffset>0x00</addressOffset>
          <fields>
            <field>
              <name>MODER0</name>
              <bitOffset>0</bitOffset>
              <bitWidth>2</bitWidth>
            </field>
            <field>
              <name>MODE</name>
              <bitOffset>4</bitOffset>
              <bitWidth>4</bitWidth>
            </field>
          </fields>
        </register>
        <register>
          <name>IDR</name>
          <description>Input</description>
          <addressOffset>0x10</addressOffset>
          <resetValue>0x00000000</resetValue>
        </register>
      </registers>
    </peripheral>
  </peripherals>
</device>
"""


def field_mask(bit_offset, bit_width):
    return ((1 << bit_width) - 1) << bit_offset


def main():
    installed = importlib.metadata.version("cmsis-svd")
    if installed != EXPECTED:
        raise SystemExit(f"expected cmsis-svd=={EXPECTED}, found {installed}")
    from cmsis_svd import SVDParser
    from cmsis_svd.parser import SVDParserValidationError

    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "probe.svd"
        path.write_text(SVD)
        device = SVDParser.for_xml_file(path).get_device(xml_validation=True)
        if device.name != "PROBE" or device.width != 32 or device.reset_value != DEVICE_RESET:
            raise SystemExit("device name, width, or reset value did not match the fixture")
        peripherals = list(device.get_peripherals())
        if len(peripherals) != 1 or peripherals[0].name != "GPIOA":
            raise SystemExit("expected one GPIOA peripheral")
        gpio = peripherals[0]
        if gpio.base_address != BASE:
            raise SystemExit(f"GPIOA base {gpio.base_address:#x} != {BASE:#x}")
        registers = {register.name: register for register in gpio.registers}
        moder = registers["MODER"]
        idr = registers["IDR"]
        if BASE + moder.address_offset != 0x40020000:
            raise SystemExit("MODER absolute address is not 0x40020000")
        if BASE + idr.address_offset != 0x40020010:
            raise SystemExit("IDR absolute address is not 0x40020010")
        if moder.size != 32 or moder.reset_value != DEVICE_RESET:
            raise SystemExit("MODER did not inherit width 32 and reset 0xA5A5A5A5")
        if idr.size != 32 or idr.reset_value != 0:
            raise SystemExit("IDR did not keep its own reset value of 0")
        fields = {field.name: field for field in moder.fields}
        if field_mask(fields["MODER0"].bit_offset, fields["MODER0"].bit_width) != 0x3:
            raise SystemExit("MODER0 mask is not 0x3")
        if field_mask(fields["MODE"].bit_offset, fields["MODE"].bit_width) != 0xF0:
            raise SystemExit("MODE mask is not 0xF0")

        broken = Path(directory) / "broken.svd"
        broken.write_text("<device><name>X</name></device>\n")
        try:
            SVDParser.for_xml_file(broken).get_device(xml_validation=True)
        except SVDParserValidationError:
            pass
        else:
            raise SystemExit("an SVD missing schemaVersion was accepted")

    print(
        f"cmsis-svd {installed}: GPIOA 0x40020000, MODER inherits reset 0xA5A5A5A5, "
        "MODE mask 0xF0, missing schemaVersion rejected"
    )


if __name__ == "__main__":
    main()
