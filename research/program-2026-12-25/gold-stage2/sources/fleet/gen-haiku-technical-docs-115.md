Model: claude-haiku-5-5
Genre: technical-docs
Topic: setting up a standalone barcode reader for a tiny volunteer-run shop
Prompt: Write a technical documentation section about setting up a standalone barcode reader for a tiny volunteer-run shop (120-350 words)

# Setting Up a Standalone Barcode Reader

This section covers connecting a USB barcode scanner to the shop's checkout computer. The scanner works as a keyboard: it types each scanned code into whatever field has focus, so no drivers or extra software are needed.

## Requirements

- A USB barcode scanner that supports HID keyboard mode (most 1D scanners do)
- The checkout computer, running any OS with a text editor
- The shop's inventory or point-of-sale program

## Installation

1. Plug the scanner into a USB port on the checkout computer. Avoid USB hubs if possible.
2. Wait a few seconds. The OS should detect it as a keyboard.
3. Open a plain text editor (such as Notepad or gedit) and scan a test barcode. The number should appear on the screen, followed by a line break.

## Configuration

Most scanners are configured by scanning setup barcodes listed in the manufacturer's manual. Check these settings:

- **Suffix:** Set to Enter (CR). This submits each code automatically.
- **Symbologies:** Enable only the formats your products use, such as Code 128, EAN-13, or UPC-A. Fewer formats means fewer misreads.
- **Prefix/suffix stripping:** Disable unless the manual says otherwise.

## Verification

Scan three items from different product types and confirm that each code matches the label exactly. If the output is garbled or has extra characters, re-scan the configuration barcode for the suffix setting.

## Troubleshooting

- **No output:** Try a different USB port, then check that the scanner's power LED is on.
- **Output goes to the wrong window:** Click the input field in the shop program before scanning.
- **Double entries:** The scanner may be sending the code twice. Check the manual's "beep" or "duplicate delay" settings.
