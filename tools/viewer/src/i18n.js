// Korean UI strings and display names for clips / expressions.

export const UI = {
  loading: '불러오는 중…',
  failed: '모델을 불러오지 못했습니다',
  noWebgl: '이 기기/브라우저에서는 WebGL을 사용할 수 없습니다',
  hint: '드래그: 회전 · 휠/두 손가락: 확대 · 우클릭/두 손가락 드래그: 이동',
  view: '보기',
  viewHero: '3/4',
  viewFront: '정면',
  viewSide: '측면',
  viewBack: '후면',
  animation: '애니메이션',
  restPose: '기본 자세',
  pause: '일시정지',
  play: '재생',
  speed: '속도',
  expression: '표정',
  exprDefault: '기본',
  fineTune: '세부 조절',
  lod: 'LOD (디테일 단계)',
  display: '표시',
  autoRotate: '자동 회전',
  wireframe: '와이어프레임',
  skeleton: '스켈레톤',
  shadow: '바닥 그림자',
  bloom: '발광 효과',
  bloomNone: '발광 재질 없음',
  triangles: '삼각형',
  meshes: '메시',
  bones: '본',
  clips: '애니메이션',
  morphs: '표정',
  panelOpen: '패널 열기',
  panelClose: '패널 접기',
};

const NAMES = {
  // animation clips
  idle: '대기',
  walk: '걷기',
  run: '달리기',
  jump: '점프',
  sit: '앉기',
  sleep: '잠자기',
  eat: '먹기',
  happy: '기쁨',
  // expressions (labels follow the design sheet)
  default: '기본',
  neutral: '기본',
  joy: '기쁨',
  smile: '미소',
  angry: '화남',
  anger: '화남',
  surprised: '놀람',
  surprise: '놀람',
  sleepy: '졸림',
  pain: '아픔',
  hurt: '아픔',
  sad: '슬픔',
  blink: '깜빡임',
  blink_l: '깜빡임 (왼쪽)',
  blink_r: '깜빡임 (오른쪽)',
  eyes_closed: '눈 감기',
  mouth_open: '입 벌리기',
};

/**
 * Korean display name for a clip or morph target name, or null when unknown.
 * Prefixes such as "Expr_" / "Face." are ignored.
 */
export function koName(name) {
  const key = String(name)
    .replace(/^.*\|/, '')
    .replace(/^(expr|exp|expression|face|anim|shape|bs|morph)[\s._-]+/i, '')
    .replace(/([a-z])([A-Z])/g, '$1_$2')
    .toLowerCase()
    .replace(/[\s.-]+/g, '_');
  return NAMES[key] || null;
}
