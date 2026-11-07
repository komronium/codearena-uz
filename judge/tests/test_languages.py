import os
import tempfile

import pytest

from judge.sandbox import SOURCE_FILENAME, compile, run_tests

pytestmark = pytest.mark.skipif(os.environ.get("JUDGE_TESTS") != "1", reason="needs docker; set JUDGE_TESTS=1")

A_PLUS_B_SOURCE = {
    "cpp": "#include <iostream>\nint main(){long long a,b;std::cin>>a>>b;std::cout<<a+b<<std::endl;}\n",
    "java": "import java.util.Scanner;\npublic class Main{public static void main(String[] a){"
            "Scanner s=new Scanner(System.in);long x=s.nextLong(),y=s.nextLong();System.out.println(x+y);}}\n",
    "node": "const l=require('fs').readFileSync(0,'utf8').trim().split(/\\s+/).map(Number);"
            "console.log(l[0]+l[1]);\n",
    "pypy": "a, b = map(int, input().split())\nprint(a + b)\n",
    "go": "package main\nimport (\"bufio\";\"fmt\";\"os\")\nfunc main(){in:=bufio.NewReader(os.Stdin);var a,b int64;"
          "fmt.Fscan(in,&a,&b);fmt.Println(a+b)}\n",
}


class Lang:
    def __init__(self, code, docker_image, compile_cmd, run_cmd, tl_multiplier):
        self.code, self.docker_image, self.compile_cmd, self.run_cmd, self.tl_multiplier = (
            code, docker_image, compile_cmd, run_cmd, tl_multiplier)


LANGS = {
    "cpp": Lang("cpp", "codearena-judge-cpp", "g++ -O2 -o main main.cpp", "./main", 1.0),
    "java": Lang("java", "codearena-judge-java", "javac Main.java", "java Main", 3.0),
    "node": Lang("node", "codearena-judge-node", "", "node main.js", 2.0),
    "pypy": Lang("pypy", "codearena-judge-pypy", "", "pypy3 main.py", 2.0),
    "go": Lang("go", "codearena-judge-go", "cp -r /opt/gocache /tmp/gocache && go build -o main main.go", "./main", 1.5),
}


def _src(lang_code: str, code: str) -> str:
    # Compiled langs need 0o777 (nobody writes build output); interpreted 0o755.
    d = tempfile.mkdtemp(dir=os.environ.get("JUDGE_WORK_DIR"))
    lang = LANGS[lang_code]
    os.chmod(d, 0o777 if lang.compile_cmd else 0o755)
    path = os.path.join(d, SOURCE_FILENAME[lang_code])
    with open(path, "w") as f:
        f.write(code)
    os.chmod(path, 0o644)
    return d


@pytest.mark.parametrize("lang_code", ["cpp", "java", "node", "pypy", "go"])
def test_a_plus_b_ac(lang_code):
    lang = LANGS[lang_code]
    d = _src(lang_code, A_PLUS_B_SOURCE[lang_code])
    ok, log = compile(lang, d)
    assert ok, log
    out, verdict, ms, kb = run_tests(lang, d, ["1 2\n"], 1000, 128)[0]
    assert verdict == "OK" and out.strip() == "3" and kb > 0


FLOOD_SOURCE = {
    "cpp": "#include <cstdio>\nint main(){static char b[65536]; for(auto&c:b)c='x';"
           " while(1) fwrite(b,1,sizeof b,stdout);}\n",
    "java": "public class Main{public static void main(String[] a){String s=\"x\".repeat(65536);"
            "while(true) System.out.print(s);}}\n",
    "node": "const s='x'.repeat(65536); while(true) process.stdout.write(s);\n",
    "pypy": "import sys\ns = 'x' * 65536\nwhile True:\n    sys.stdout.write(s)\n",
    "go": "package main\nimport \"os\"\nfunc main(){b:=make([]byte,65536);for i:=range b{b[i]='x'};for{os.Stdout.Write(b)}}\n",
}


@pytest.mark.parametrize("lang_code", ["cpp", "java", "node", "pypy", "go"])
def test_output_flood_is_ole(lang_code):
    # Only C++ dies of SIGXFSZ; Java and Node keep running with failed writes, so the
    # verdict has to come from the capped output size, not from how the program ended.
    lang = LANGS[lang_code]
    d = _src(lang_code, FLOOD_SOURCE[lang_code])
    ok, log = compile(lang, d)
    assert ok, log
    res = run_tests(lang, d, [""], 1000, 256, output_limit=1 << 20)
    assert [v for _, v, _, _ in res] == ["OLE"]


def test_go_reports_a_compile_error_and_compiles_fast_with_the_warm_cache():
    import time
    lang = LANGS["go"]
    d = _src("go", "package main\nfunc main() { var x int = \"text\" }\n")
    ok, log = compile(lang, d)
    assert not ok and "main.go" in log
    d = _src("go", A_PLUS_B_SOURCE["go"])
    start = time.monotonic()
    ok, log = compile(lang, d)
    assert ok, log
    assert time.monotonic() - start < 8  # a cold build of the standard library takes 10+ seconds: the cache is warm


def _sleeper(milliseconds):
    return ("package main\nimport \"time\"\nfunc main(){ time.Sleep(%d * time.Millisecond) }\n" % milliseconds)


@pytest.mark.parametrize("sleep_ms, verdict", [(1200, "OK"), (1700, "TLE")])
def test_a_fractional_limit_is_enforced_at_the_limit_not_cut_to_whole_seconds(sleep_ms, verdict):
    """Go's multiplier makes a 1000 ms problem a 1.5 s one. busybox `timeout` used to kill at 1 s and call a run that was
    still inside its limit MLE; now 1.2 s passes and 1.7 s is a TLE (never MLE)."""
    lang = LANGS["go"]
    d = _src("go", _sleeper(sleep_ms))
    ok, log = compile(lang, d)
    assert ok, log
    assert run_tests(lang, d, [""], 1000, 128)[0][1] == verdict
