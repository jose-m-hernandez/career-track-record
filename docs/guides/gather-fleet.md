# How many repositories declare a package in this family?

Use one dependency snapshot you have permission to read. Keep the file name,
snapshot date and package prefix with the count. Two snapshots can cover
different repositories. A declaration tells you nothing about use, deployment,
ownership or who wrote the code.

```text
track-record gather fleet SNAPSHOT --prefix PREFIX [--exclude-repo NAME ...]
                          [--snapshot-date YYYY-MM-DD] [--list]
```

Give a nonempty, literal package prefix. Repeat `--exclude-repo` for each
repository to leave out, such as the library's own repository. Use `--list` to
see the remaining names in sorted order. Supply the date you believe the
snapshot was taken. If you omit it, the report says “snapshot date: not declared”.
The command never infers a date from the file.

## Example

Suppose `b.json` contains this invented snapshot.

```json
{
  "@example-scope/lib-core": {
    "app-one": ["web/^3.1.0", "tools/~2.9.4"],
    "core-lib": ["3.1.0"]
  },
  "@example-scope/lib-ui": ["app-one", "app-two"]
}
```

```sh
track-record gather fleet b.json --prefix @example-scope/lib- --exclude-repo core-lib --snapshot-date 2026-01-01 --list
```

Four declaration rows remain. Three belong to `app-one`, which counts once
across both packages. The report gives you this sentence to quote.

> 2 repos declare a package starting @example-scope/lib- in b.json (snapshot date 2026-01-01), excluding core-lib

## Reading the report

The command reads plain JSON or gzip with a `.gz` suffix. The SHA-256 and byte
count identify the file as supplied, including compression. It detects two layouts.

- **Shape A** reads only `packages.node`. Each package's `usage` list has one
  row per declaration, with a `repo` and a version `spec`.
- **Shape B** maps each package to repositories and their lists of entries,
  as for `lib-core` above. The version follows the last slash. A list of
  repository names, as for `lib-ui`, carries no versions.

An invented Shape A snapshot, where each key under `packages.node` is a package name:

```json
{"packages": {"node": {
  "@example-scope/lib-core": {"usage": [
    {"repo": "app-one", "spec": "^3.1.0"},
    {"repo": "app-two", "spec": "~2.9.4"}]},
  "@example-scope/lib-ui": {"usage": [
    {"repo": "app-two", "spec": "1.0.0"}]}
}}}
```

The report ranks up to five packages by distinct repository count. The major
range uses the first run of digits followed by a dot in each remaining version.
Values such as `latest` and `workspace:*` contribute no major. If none qualify,
the range is omitted. Packages with no remaining declarations appear separately
and do not count toward the totals.

Before reporting, the command checks that it counts two distinct repositories
in a temporary snapshot. It leaves no output file.

## Exit codes

- **0** means at least one declaring repository remains.
- **1** means packages matched but no declaring repository remains after exclusions.
- **2** means the control failed (`DEAD`), the command could not read the snapshot,
  the input or options were invalid, or no package matched. Check the prefix,
  snapshot layout and ecosystem before drawing a conclusion.
