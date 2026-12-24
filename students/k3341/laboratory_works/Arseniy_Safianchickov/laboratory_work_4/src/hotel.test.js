import test from 'node:test'
import assert from 'node:assert/strict'
import { occupancy } from './hotel.js'

test('День выезда свободен, два гостя занимают один номер', () => {
  const stays = [
    { room: 1, check_in: '2026-10-01', check_out: '2026-10-05' },
    { room: 2, check_in: '2026-10-03', check_out: null },
    { room: 2, check_in: '2026-10-05', check_out: '2026-10-07' },
    { room: 3, check_in: '2026-10-06', check_out: null },
  ]
  assert.deepEqual(occupancy(stays, '2026-10-05'), new Map([[2, 2]]))
  assert.deepEqual(occupancy(stays, '2026-10-07'), new Map([[2, 1], [3, 1]]))
})
