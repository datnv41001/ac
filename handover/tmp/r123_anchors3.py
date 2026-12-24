import re, subprocess, sys
repo, out = sys.argv[1], sys.argv[2]
def git(*a): return subprocess.run(["git","-C",repo,*a],capture_output=True,encoding="utf-8",check=True).stdout.replace("\r\n","\n")
led = git("show","HEAD:docs/AMC-AUTO-DEV-LEDGER.md").split("\n")
vk = next(r for r in led if r.startswith("| Việc kế |"))
cp = next(r for r in led if r.startswith("**Checkpoint cho lượt kế"))
L=[]
i = vk.index("Việc kế: lượt 123")
L.append("### VK plan full: "+vk[i:i+520])
for mm in re.finditer(r"ở đầu lượt 122", cp):
    L.append("### CP ctx 122: ..."+cp[max(0,mm.start()-160):mm.start()+90].replace("\n"," "))
for mm in re.finditer(r"sau chuỗi", cp):
    L.append("### CP sauchuoi: ..."+cp[max(0,mm.start()-220):mm.start()+60])
j = vk.index("Việc kế: lượt 123")
open(out,"w",encoding="utf-8",newline="\n").write("\n".join(L)+"\n")
print(len(L))
