# 06 웹페이지

포트폴리오(`/`)와 프로토타입(`/prototype`)은 이 앱 하나다. 본문은 `content/`의 마크다운에서 읽고, 숫자는 `npm run sync-data`가 `public/data`로 복사한 파일에서 읽는다.

```powershell
cd 06_웹페이지
npm install
npm run dev
npm run test
npm run lint
npm run build
```

`npm run dev`와 `npm run build` 앞에 데이터 동기화가 붙는다. 프로토타입은 브라우저 안에서만 돌고, 외부 API는 쓰지 않는다.
