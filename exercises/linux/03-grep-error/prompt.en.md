Each line of `app.log` starts with a timestamp and a level: `INFO`, `WARN`, or `ERROR`. One line mentions lowercase `error` in the message. That line is not an error-level record.

Print every full line whose level is `ERROR`, in file order, unchanged.
