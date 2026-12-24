CODE_DIGITS = 6
CHECKOUT_GRACE = 15 * 60            # a code keeps working this long after checkout
MAX_STAY = 90 * 24 * 3600
WRONG_TRIES_ALLOWED = 5
LOCKOUT_WINDOW = 15 * 60
KEEP_EXPIRED = 30 * 24 * 3600       # then the cleanup job removes the code
CHECK_CACHE_SECONDS = 60            # how long a gateway remembers a code it has looked up
STORE_RETRIES = 2                   # extra attempts after a store timeout
