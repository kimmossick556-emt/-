// 갓월드 서버: 정적 파일 제공 + (2단계부터) AI 호출 중계.
// API 키는 환경변수 ANTHROPIC_API_KEY로만 읽고, 응답·로그 어디에도 내보내지 않는다.
import express from 'express';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.dirname(fileURLToPath(import.meta.url));

export function createApp() {
  const app = express();
  app.disable('x-powered-by');

  // 1단계: 중계 없음 → 브라우저는 항상 모의 두뇌를 쓴다
  app.get('/api/status', (_req, res) => {
    res.json({ hasKey: Boolean(process.env.ANTHROPIC_API_KEY), relay: false });
  });

  app.use('/src', express.static(path.join(root, 'src')));
  app.use(express.static(path.join(root, 'public')));
  return app;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const port = Number(process.env.PORT) || 3000;
  createApp().listen(port, () => {
    console.log(`갓월드 실행 중: http://localhost:${port}`);
    console.log(process.env.ANTHROPIC_API_KEY ? 'API 키 감지됨(1단계는 모의 모드로만 동작)' : 'API 키 없음 → 모의 모드');
  });
}
