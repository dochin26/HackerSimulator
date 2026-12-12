import Head from "next/head";
import type { ReactNode } from "react";
export default function Frame({ children }: { children: ReactNode }) {
  return (
    <>
      <Head>
        <title>初出勤 | Hacker Simulator</title>
      </Head>
      <header>
        <b className="brand">▰ &nbsp; HACKER SIMULATOR</b>
        <span>OPS-LAB</span>
      </header>
      <main>{children}</main>
    </>
  );
}
