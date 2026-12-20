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

  // Inorder positions keep lone children on the correct side of their parent.
  const radius = Math.min(48, Math.max(16, ...nodes.map(n => String(n.value).length * 4 + 6)));
  const gap = radius + 10;
  let column = 0;
  function position(node) {
    if (!node) return;
    position(node.left);
    node.x = gap * (++column);
    node.y = gap + node.depth * (2 * radius + 26);
    position(node.right);
  }
  position(nodes[0]);
  const width = (column + 1) * gap, height = nodes.at(-1).y + gap;
  const edges = nodes.map(n => [n.left, n.right].map(child => child ?
    `<line x1="${n.x}" y1="${n.y}" x2="${child.x}" y2="${child.y}"/>` : "").join("")).join("");
  const labels = nodes.map(({x,y,value}) => {
    const label = String(value);
    const short = label.length > 10 ? label.slice(0,9) + "…" : label;
    return `<g transform="translate(${x} ${y})"><title>${escapeHtml(label)}</title><circle r="${radius}" fill="var(--raise)" stroke="var(--coText)"/><text text-anchor="middle" dy=".35em" fill="var(--ink)">${escapeHtml(short)}</text></g>`;
  }).join("");
  return `<svg role="img" aria-label="${escapeHtml(name)} binary tree, ${nodes.length} nodes" width="${width}" height="${height}" style="display:block;margin:auto;font:13px monospace"><g stroke="var(--mute)" stroke-width="1.5">${edges}</g>${labels}</svg>`;
}
