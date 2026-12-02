const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const renderer = fs.readFileSync(path.join(__dirname, '../renderer/src/main.tsx'), 'utf8');

test('Autonomous workspace consumes backend APIs', () => {
  assert.match(renderer, /\/api\/autonomy\/goals/);
  assert.match(renderer, /\/api\/autonomy\/agents/);
  assert.match(renderer, /\/api\/autonomy\/approvals/);
  assert.match(renderer, /Execution graph/);
  assert.match(renderer, /Approval center/);
});

test('Goal controls do not use fake execution state', () => {
  assert.match(renderer, /submitAutonomousGoal/);
  assert.match(renderer, /executeAutonomousGoal/);
  assert.doesNotMatch(renderer, /setTimeout\(.*COMPLETED/);
});
