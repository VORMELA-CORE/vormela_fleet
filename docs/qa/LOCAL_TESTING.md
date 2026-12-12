# Testing locally

## With a permanent test site

If `fleet-test.localhost` exists, use it and skip the next section.

## Without one

The bench's MariaDB needs its root password, which sessions do not have. Phases 1 to 3 used a private MariaDB in a
temporary folder `T` (keep the path short: socket paths are limited to about 100 characters).

```sh
mariadb-install-db --no-defaults --datadir=$T/data --auth-root-authentication-method=normal
setsid nice mariadbd --no-defaults --datadir=$T/data --socket=$T/m.sock --skip-networking \
  --character-set-server=utf8mb4 --collation-server=utf8mb4_unicode_ci --pid-file=$T/pid >$T/server.log 2>&1 &
mariadb --no-defaults -S $T/m.sock -uroot -e "alter user root@localhost identified by 'throwaway'"
cd <bench>
nice bench new-site fleet-test.localhost --db-socket $T/m.sock --db-root-username root \
  --db-root-password throwaway --admin-password admin --install-app erpnext
nice bench --site fleet-test.localhost set-config allow_tests true
```

**Always remove it before the session ends**, or the bench keeps a site with no database:

```sh
nice bench purge-jobs --site fleet-test.localhost   # without --site this empties every site's queue
rm -r sites/fleet-test.localhost
mariadb-admin --no-defaults -S $T/m.sock -uroot -pthrowaway shutdown
```

Installing a site also needs Redis. If the bench is not running, start private ones on its ports:

```sh
for p in 11000 13000; do redis-server --port $p --bind 127.0.0.1 --daemonize yes --save "" --pidfile $T/redis$p.pid --dir $T; done
```

Stop them with `kill $(cat $T/redis11000.pid $T/redis13000.pid)`, or `bench start` will fail.

**If the bench is running**, give the test site its own Redis right after `new-site`, before `install-app`, or the running processes cache their code's hooks for
it and a new permission rule seems not to work:

```sh
redis-server --port 12999 --bind 127.0.0.1 --daemonize yes --save "" --dir $T --pidfile $T/redis.pid
nice bench --site fleet-test.localhost set-config redis_cache redis://127.0.0.1:12999
nice bench --site fleet-test.localhost set-config redis_queue redis://127.0.0.1:12999
```

## Running the code of a worktree

The bench imports the main checkout. Prefix every command with `PYTHONPATH=<worktree>`.

## Upgrade test (not in CI)

1. Install the app without `PYTHONPATH`, giving the released code on `version-16`.
2. Add some data that existing users would have.
3. `migrate` with `PYTHONPATH=<worktree>`, then `migrate` again, then run the tests.

## Test data on a bare site

A new site has no setup-wizard data. The helpers in `vormela_fleet/tests/utils.py` create what the tests need.
For screen checks, the headless browser in `<bench>/chromium` works with `uvx --with playwright python`.
