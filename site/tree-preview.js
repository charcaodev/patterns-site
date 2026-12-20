// LeetCode level order only allocates child slots for non-null parents.
function treePreview(values, name, escapeHtml) {
  if (!values.length || values[0] === null) return "Empty tree";
  const nodes = [{value: values[0], depth: 0}];
  let index = 1;
  for (const parent of nodes) {
    for (const side of ["left", "right"]) {
      if (index >= values.length) break;
      const value = values[index++];
      if (value === null) continue;
      if (nodes.length === 255) return "Preview limited to trees with up to 255 nodes.";
      parent[side] = {value, depth: parent.depth + 1};
      nodes.push(parent[side]);
    }
  }

  const radius = Math.min(48, Math.max(16, ...nodes.map(n => String(n.value).length * 4 + 6)));
  const gap = radius + 10;
  // Measure each subtree's horizontal bounds per row relative to its root.
  // Separate siblings just enough to keep every shared row clear.
  function layout(node) {
    const left = node.left ? layout(node.left) : [];
    const right = node.right ? layout(node.right) : [];
    let offset = gap;
    for (let i = 0; i < Math.min(left.length, right.length); i++) {
      offset = Math.max(offset, gap + (left[i].max - right[i].min) / 2);
    }
    node.offset = offset;
    const rows = [{min: 0, max: 0}];
    for (let i = 0; i < Math.max(left.length, right.length); i++) {
      rows.push({
        min: left[i] ? left[i].min - offset : right[i].min + offset,
        max: right[i] ? right[i].max + offset : left[i].max - offset
      });
    }
    return rows;
  }

  const bounds = layout(nodes[0]);
  const center = gap + Math.max(...bounds.map(row => Math.max(-row.min, row.max)));
  nodes[0].x = center;
  for (const node of nodes) {
    node.y = gap + node.depth * (2 * radius + 26);
    if (node.left) node.left.x = node.x - node.offset;
    if (node.right) node.right.x = node.x + node.offset;
  }
  const width = center * 2, height = nodes.at(-1).y + gap;
  const edges = nodes.map(n => [n.left, n.right].map(child => child ?
    `<line x1="${n.x}" y1="${n.y}" x2="${child.x}" y2="${child.y}"/>` : "").join("")).join("");
  const labels = nodes.map(({x,y,value}) => {
    const label = String(value);
    const short = label.length > 10 ? label.slice(0,9) + "…" : label;
    return `<g transform="translate(${x} ${y})"><title>${escapeHtml(label)}</title><circle r="${radius}" fill="var(--raise)" stroke="var(--coText)"/><text text-anchor="middle" dy=".35em" fill="var(--ink)">${escapeHtml(short)}</text></g>`;
  }).join("");
  return `<svg role="img" aria-label="${escapeHtml(name)} binary tree, ${nodes.length} nodes" width="${width}" height="${height}" style="display:block;margin:auto;font:13px monospace"><g stroke="var(--mute)" stroke-width="1.5">${edges}</g>${labels}</svg>`;
}
