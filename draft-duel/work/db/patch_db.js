// Usage: node patch_db.js <in.html> <out.html>
// Applies ONLY mechanical fixes (exact string replacements, each must match exactly once).
// Audit result: no mechanical defects found, so FIXES is empty and out.html is byte-identical to in.html.
const fs=require('fs');
const FIXES=[
  // {find:'exact old text', replace:'exact new text', why:'reason'}
];
const [,,inp,outp]=process.argv;
if(!inp||!outp){console.error('usage: node patch_db.js <in.html> <out.html>');process.exit(2)}
let s=fs.readFileSync(inp,'utf8');
for(const f of FIXES){const n=s.split(f.find).length-1;if(n!==1){console.error('ASSERT FAIL ('+n+' matches): '+f.why);process.exit(1)}s=s.replace(f.find,()=>f.replace)}
fs.writeFileSync(outp,s);console.log('applied '+FIXES.length+' fixes -> '+outp);
