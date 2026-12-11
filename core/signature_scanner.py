import json
import os
import re


class DynamicSignatureScanner:
    """Scans firmware binaries for instruction patterns with wildcard support."""

    def __init__(self, rom_path: str):
        if not os.path.exists(rom_path):
            raise FileNotFoundError(f"ROM file not found: {rom_path}")
        with open(rom_path, "rb") as f:
            self.rom_data = f.read()

    def find_pattern(self, hex_pattern: str) -> int | None:
        """Finds the starting offset of a hex byte pattern (supports '??' wildcards)."""
        tokens = hex_pattern.strip().split()
        regex_parts = []
        for token in tokens:
            if token == "??":
                regex_parts.append(b".")
            else:
                regex_parts.append(re.escape(bytes.fromhex(token)))

        pattern = b"".join(regex_parts)
        match = re.search(pattern, self.rom_data, re.DOTALL)
        return match.start() if match else None

    def scan_all(self, signature_rules: dict[str, str]) -> dict[str, str | None]:
        """Scans multiple named patterns and returns a dictionary of hex addresses."""
        results = {}
        for name, pattern in signature_rules.items():
            addr = self.find_pattern(pattern)
            results[name] = hex(addr) if addr is not None else None
        return results


if __name__ == "__main__":
    mock_rom_path = "mock_rom.bin"
    dummy_rom = b"\x00" * 128 + bytes.fromhex("0AF012341F") + b"\xFF" * 64
    with open(mock_rom_path, "wb") as f:
        f.write(dummy_rom)

    try:
        scanner = DynamicSignatureScanner(mock_rom_path)
        rules = {"POP_ER0_RT": "0A F0 ?? ?? 1F"}
        scan_results = scanner.scan_all(rules)
        print("Signature Scan Results:", json.dumps(scan_results, indent=2))
        assert scan_results["POP_ER0_RT"] == "0x80", "Expected gadget at 0x80"
        print("All unit assertions passed!")
    finally:
        if os.path.exists(mock_rom_path):
            os.remove(mock_rom_path)
