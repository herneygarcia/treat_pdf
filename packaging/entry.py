"""Entry point PyInstaller freezes: the desktop launcher's main()."""

import sys

from treat_pdf.desktop.launcher import main

sys.exit(main())
