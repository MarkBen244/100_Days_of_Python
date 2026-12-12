import logging

# Tests deliberately trigger errors; this keeps their log messages out of the test output.
# (assertLogs still works - it adds its own handler while it runs.)
logging.getLogger().addHandler(logging.NullHandler())
