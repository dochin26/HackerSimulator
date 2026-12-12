import Head from "next/head";
import type { ReactNode } from "react";
export default function Frame({
  children,
  title,
}: {
  children: ReactNode;
  title: string;
}) {
  return (
    <>
      <Head>
        <title>{title + " | Hacker Simulator"}</title>
      </Head>
      <header>
        <b className="brand">▰ &nbsp; HACKER SIMULATOR</b>
        <span>OPS-LAB</span>
      </header>
      <main>{children}</main>
    </>
  );
}
