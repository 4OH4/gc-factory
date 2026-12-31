## 2026-12-31: The merge check says why it didn't pass and keeps its output

A failed merge check said only which step failed, and a delivery threw the output away, so finding the failing test meant another run of 10 to 15 minutes in some projects. The check now keeps a log per PR, which `gc-factory checks <PR> --log` prints, and its last line and posted status name the failing test, or say the step was cut off. See [decision record 0084](decisions/0084-merge-check-says-why-and-keeps-its-output.md).
