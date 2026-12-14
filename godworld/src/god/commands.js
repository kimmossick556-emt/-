// 모든 신의 권능은 godCommand(type, params) 한 경로로 실행한다.
// 패널 버튼·명령창·실행 취소가 전부 이 함수를 부른다.
// 4단계에서 이력과 실행 취소(최근 20개)를 이 경로에 붙인다.
import { timeCommands } from './time.js';

export const COMMANDS = {
  ...timeCommands,
};

/**
 * @returns {{ok:true, type:string, result:any} | {ok:false, type:string, error:string}}
 */
export function godCommand(game, type, params = {}) {
  const def = COMMANDS[type];
  if (!def) return { ok: false, type, error: `알 수 없는 명령: ${type}` };
  if (params === null || typeof params !== 'object' || Array.isArray(params)) {
    return { ok: false, type, error: '명령 인자는 객체여야 한다' };
  }
  const error = def.validate?.(game, params);
  if (error) return { ok: false, type, error };
  const result = def.apply(game, params);
  return { ok: true, type, result };
}

export function listCommands() {
  return Object.entries(COMMANDS).map(([type, def]) => ({ type, label: def.label, params: def.params }));
}
