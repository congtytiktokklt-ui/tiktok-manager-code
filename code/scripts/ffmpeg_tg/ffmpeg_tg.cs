// Chuong trinh dung giua app Tiktok Manager va ffmpeg (25/12/2026, nguoi dung duyet).
// App ep "-refs 1" khi dung card; GTX 10xx khong nhan → bo DUNG tham so do, CHI o lenh h264_nvenc. Moi lenh khac chuyen nguyen van.
// Nam o %APPDATA%\TiktokManager\bin\ffmpeg.exe, goi ffmpeg_goc.exe canh no. Cai/go: scripts/cai_ffmpeg_tg.py
using System; using System.IO; using System.Runtime.InteropServices; using System.Text; using System.Text.RegularExpressions;
static class P {
  [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)] struct SI { public int cb; public string r1, desk, title; public int x, y, xs, ys, xc, yc, fill, flags; public short show, r2; public IntPtr r3, i, o, e; }
  [StructLayout(LayoutKind.Sequential)] struct PI { public IntPtr p, t; public int pid, tid; }
  [StructLayout(LayoutKind.Sequential)] struct JB { public long a, b; public uint flags; public UIntPtr min, max; public uint n; public UIntPtr aff; public uint pri, sch; }
  [StructLayout(LayoutKind.Sequential)] struct JE { public JB b; public ulong i1, i2, i3, i4, i5, i6; public UIntPtr m1, m2, m3, m4; }
  [DllImport("kernel32", CharSet = CharSet.Unicode)] static extern IntPtr GetCommandLineW();
  [DllImport("kernel32", CharSet = CharSet.Unicode, SetLastError = true)] static extern bool CreateProcessW(string app, StringBuilder cmd, IntPtr a, IntPtr b, bool inh, uint fl, IntPtr env, string dir, ref SI si, out PI pi);
  [DllImport("kernel32")] static extern IntPtr GetStdHandle(int n);
  [DllImport("kernel32")] static extern bool SetHandleInformation(IntPtr h, uint m, uint f);
  [DllImport("kernel32")] static extern uint GetConsoleCP();
  [DllImport("kernel32")] static extern uint ResumeThread(IntPtr t);
  [DllImport("kernel32")] static extern uint WaitForSingleObject(IntPtr h, uint ms);
  [DllImport("kernel32")] static extern bool GetExitCodeProcess(IntPtr h, out uint c);
  [DllImport("kernel32")] static extern bool TerminateProcess(IntPtr h, uint c);
  [DllImport("kernel32", CharSet = CharSet.Unicode)] static extern IntPtr CreateJobObjectW(IntPtr a, string n);
  [DllImport("kernel32")] static extern bool SetInformationJobObject(IntPtr j, int c, ref JE i, int l);
  [DllImport("kernel32")] static extern bool AssignProcessToJobObject(IntPtr j, IntPtr p);
  [DllImport("kernel32")] static extern bool SetConsoleCtrlHandler(IntPtr h, bool add);
  static int Main() {
    string thu = AppDomain.CurrentDomain.BaseDirectory, goc = Path.Combine(thu, "ffmpeg_goc.exe"), cmd = Marshal.PtrToStringUni(GetCommandLineW());
    int k = cmd.IndexOf(" -c:v h264_nvenc ", StringComparison.Ordinal); bool card = k >= 0, bo = false;
    if (card) { var m = new Regex(@" -refs 1(?= )").Match(cmd, k); if (m.Success) { cmd = cmd.Remove(m.Index, m.Length); bo = true; } }
    var si = new SI(); si.cb = Marshal.SizeOf(typeof(SI)); si.flags = 0x100;
    si.i = GetStdHandle(-10); si.o = GetStdHandle(-11); si.e = GetStdHandle(-12);
    foreach (var h in new[] { si.i, si.o, si.e }) if (h != IntPtr.Zero && h != new IntPtr(-1)) SetHandleInformation(h, 1, 1);
    IntPtr job = CreateJobObjectW(IntPtr.Zero, null); var je = new JE(); je.b.flags = 0x2000;   // cha chet → ffmpeg chet theo
    SetInformationJobObject(job, 9, ref je, Marshal.SizeOf(typeof(JE)));
    SetConsoleCtrlHandler(IntPtr.Zero, false);
    PI pi; uint fl = 4u | (GetConsoleCP() == 0 ? 0x08000000u : 0u); var t0 = DateTime.Now;
    if (!CreateProcessW(goc, new StringBuilder(cmd, cmd.Length + 1), IntPtr.Zero, IntPtr.Zero, true, fl, IntPtr.Zero, null, ref si, out pi)) {
      Console.Error.WriteLine("ffmpeg_tg: khong mo duoc ffmpeg_goc.exe, loi " + Marshal.GetLastWin32Error()); return 1; }
    AssignProcessToJobObject(job, pi.p); ResumeThread(pi.t);
    WaitForSingleObject(pi.p, 0xFFFFFFFF); uint ma; GetExitCodeProcess(pi.p, out ma);
    if (card) try {
      string log = Path.Combine(thu, "ffmpeg_tg.log"); var fi = new FileInfo(log);
      if (!fi.Exists || fi.Length < 3000000) File.AppendAllText(log, string.Format("{0:dd/MM HH:mm:ss} ma={1} giay={2:0.0} bo_refs={3} giai_ma_card={4}\r\n", t0, unchecked((int)ma), (DateTime.Now - t0).TotalSeconds, bo ? 1 : 0, cmd.Contains("h264_cuvid") || cmd.Contains("-hwaccel cuda") ? 1 : 0));
    } catch { }
    return unchecked((int)ma);
  }
}
