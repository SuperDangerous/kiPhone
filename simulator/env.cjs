// Read KIPHONE_<name>, falling back to the older POCKET_<name>.
module.exports = (name) =>
  process.env["KIPHONE_" + name] ?? process.env["POCKET_" + name];
