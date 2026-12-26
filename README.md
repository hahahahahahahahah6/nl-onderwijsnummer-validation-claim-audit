# Dutch education number claim auditor

This static auditor compares documentation claims about Dutch student numbers and Netherlands education numbers with Python source evidence without executing source. It recognizes Dutch and Netherlands student or education number phrases, onderwijsnummer, onderwijsnummers, and nl.onderwijsnummer. Bare student number and education number alone are not subjects. Fenced Markdown blocks are ignored.

Evidence consists only of calls to `validate` or `is_valid` from `stdnum.nl.onderwijsnummer`, including imported aliases. Calls to `compact`, `checksum`, and other modules do not count. Finding IDs are:

```text
documented-nl-onderwijsnummer-validation-claim-false
documented-no-nl-onderwijsnummer-validation-claim-false
```

Install with `python3 -m pip install .`, then run:

```sh
nl-onderwijsnummer-validation-claim-audit audit PATH --json --verbose
```

Findings return exit status 1; clean audits return 0, and usage or I/O errors return 2. Use `--ignore ID` to suppress a finding and `--version` to display the version. Evidence confined to tests yields medium severity for a contradicted denial; production evidence yields high severity.

Runtime uses only the Python standard library and requires Python 3.9 or newer. Run tests with `python3 -m unittest discover -s tests`; optional live checks require python-stdnum 2.2.
