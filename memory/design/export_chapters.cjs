const fs = require('fs');
const vm = require('vm');
const source = fs.readFileSync('web/src/pages/PresentPage.tsx','utf8');
const start = source.indexOf('const CHAPTERS: PresenterChapter[] = ');
const end = source.indexOf('\n];',start)+3;
const expression = source.slice(start,end).replace('const CHAPTERS: PresenterChapter[] = ', 'globalThis.chapters = ');
const context = {}; vm.runInNewContext(expression,context);
fs.writeFileSync('memory/design/presenter_chapters.json',JSON.stringify(context.chapters,null,2));
console.log('chapters',context.chapters.length,'full_seconds',context.chapters.reduce((s,c)=>s+c.durationFullSec,0),'short_seconds',context.chapters.reduce((s,c)=>s+c.durationShortSec,0));
