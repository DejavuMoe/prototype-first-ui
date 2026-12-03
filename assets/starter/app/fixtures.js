/*
 * Synthetic, sanitized fixtures for the prototype, one set per name listed in
 * <html data-fixtures="...">. The review harness and ?data=<name> switch sets.
 *
 * demo   The data the design was drawn against.
 * worst  The realistic worst case for every value the surface renders: the
 *        longest name the schema accepts, an unbreakable address, a one-letter
 *        name, a missing optional field, counts of 0, 1 and 3,907, every status
 *        at once, non-Latin and right-to-left text. Spread the failures across
 *        the first rows; never use random filler nobody could produce.
 *
 * Add sets such as "one" or "many" when list length matters. Use reserved
 * domains (example.com) and invented identifiers only.
 */
window.FIXTURES = {
  demo: { items: [] },
  worst: { items: [] }
};
