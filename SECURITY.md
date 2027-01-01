# Security policy

## Report a harmful module

Report it privately: *Security* tab of this repository, then *Report a vulnerability*. Do not open a public issue
while people may still have it installed. Say which module, which version, what it does and how to see it. Never
include data about a real person.

If it is confirmed, the module or the versions concerned are withdrawn, with the reason shown to those who have them.
A tool that is running learns it within a week, or as soon as you run `make plugin-add`. To stop a module at once:

```bash
make plugin-remove ID=some_module
```

or *Disable* on the *Plugins* page.

## A flaw in Recolle itself

Report it in the [Recolle repository](https://github.com/enadeaud/recolle/blob/main/SECURITY.md), which also says what
a module can and cannot reach.
