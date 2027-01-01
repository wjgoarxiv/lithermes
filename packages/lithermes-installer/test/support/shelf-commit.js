// Loaded with --require into a spawned CLI: the throwaway shelf of a test has its own commit, and the package has no
// setting that could point a real install at another one.
require("../../src/lib/extensions").SHELF.commit = process.env.LITHERMES_TEST_SHELF_COMMIT;
