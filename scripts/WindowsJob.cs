using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Text;

namespace TacticsCopilot
{
    // Own the entire process tree. Even if PowerShell is killed, Windows closes
    // its job handle and terminates every member, including detached workers.
    public sealed class WindowsJob : IDisposable
    {
        private const uint CreateSuspended = 0x4;
        private const uint KillOnJobClose = 0x2000;
        private const int ExtendedLimitInformation = 9;

        [StructLayout(LayoutKind.Sequential)]
        private struct BasicLimit
        {
            public long PerProcessUserTime, PerJobUserTime;
            public uint Flags;
            public UIntPtr MinWorkingSet, MaxWorkingSet;
            public uint ActiveProcessLimit;
            public UIntPtr Affinity;
            public uint PriorityClass, SchedulingClass;
        }

        [StructLayout(LayoutKind.Sequential)]
        private struct ExtendedLimit
        {
            public BasicLimit Basic;
            public ulong ReadOps, WriteOps, OtherOps, ReadBytes, WriteBytes, OtherBytes;
            public UIntPtr ProcessMemory, JobMemory, PeakProcessMemory, PeakJobMemory;
        }

        [StructLayout(LayoutKind.Sequential)]
        private struct StartupInfo
        {
            public int Size;
            public IntPtr Reserved, Desktop, Title;
            public uint X, Y, XSize, YSize, XChars, YChars, Fill, Flags;
            public ushort ShowWindow, ReservedSize;
            public IntPtr ReservedBytes, Stdin, Stdout, Stderr;
        }

        [StructLayout(LayoutKind.Sequential)]
        private struct ProcessInfo
        {
            public IntPtr Process, Thread;
            public uint ProcessId, ThreadId;
        }

        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern IntPtr CreateJobObject(IntPtr attributes, IntPtr name);
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern bool SetInformationJobObject(IntPtr job, int infoClass, ref ExtendedLimit limits, int length);
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern bool AssignProcessToJobObject(IntPtr job, IntPtr process);
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        private static extern bool CreateProcess(string executable, StringBuilder command, IntPtr processAttributes,
            IntPtr threadAttributes, bool inheritHandles, uint flags, IntPtr environment, string directory,
            ref StartupInfo startup, out ProcessInfo process);
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern uint ResumeThread(IntPtr thread);
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern uint WaitForSingleObject(IntPtr handle, uint milliseconds);
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern bool GetExitCodeProcess(IntPtr process, out uint code);
        [DllImport("kernel32.dll")]
        private static extern bool TerminateProcess(IntPtr process, uint code);
        [DllImport("kernel32.dll")]
        private static extern bool CloseHandle(IntPtr handle);

        private IntPtr job, process;

        private static Win32Exception Failure(string operation)
        {
            int error = Marshal.GetLastWin32Error();
            return new Win32Exception(error, operation + ": " + new Win32Exception(error).Message);
        }

        public void Start(string executable, string arguments, string directory)
        {
            var child = new ProcessInfo();
            try
            {
                job = CreateJobObject(IntPtr.Zero, IntPtr.Zero);
                if (job == IntPtr.Zero) throw Failure("Create process job");
                var limits = new ExtendedLimit();
                limits.Basic.Flags = KillOnJobClose;
                if (!SetInformationJobObject(job, ExtendedLimitInformation, ref limits, Marshal.SizeOf(limits)))
                    throw Failure("Set process job limits");

                // The venv redirector can spawn Python immediately. Contain it
                // before any application or worker instructions can execute.
                var startup = new StartupInfo();
                startup.Size = Marshal.SizeOf(startup);
                var command = new StringBuilder("\"" + executable + "\" " + arguments);
                if (!CreateProcess(executable, command, IntPtr.Zero, IntPtr.Zero, true,
                    CreateSuspended, IntPtr.Zero, directory, ref startup, out child))
                    throw Failure("Start application Python");
                process = child.Process;
                if (!AssignProcessToJobObject(job, child.Process))
                    throw Failure("Attach application Python to process job");
                if (ResumeThread(child.Thread) == uint.MaxValue)
                    throw Failure("Resume application Python");
            }
            catch
            {
                if (child.Process != IntPtr.Zero) TerminateProcess(child.Process, 1);
                Dispose();
                throw;
            }
            finally
            {
                if (child.Thread != IntPtr.Zero) CloseHandle(child.Thread);
            }
        }

        public bool HasExited()
        {
            uint result = WaitForSingleObject(process, 0);
            if (result == uint.MaxValue) throw Failure("Wait for application Python");
            return result == 0;
        }

        public uint ExitCode()
        {
            uint code;
            if (!GetExitCodeProcess(process, out code)) throw Failure("Read application exit code");
            return code;
        }

        public void Dispose()
        {
            if (job != IntPtr.Zero)
            {
                CloseHandle(job);
                job = IntPtr.Zero;
            }
            if (process != IntPtr.Zero)
            {
                WaitForSingleObject(process, 5000);
                CloseHandle(process);
                process = IntPtr.Zero;
            }
        }
    }
}
