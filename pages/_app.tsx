import type { AppProps } from "next/app";
import "@xterm/xterm/css/xterm.css";
import "../styles.css";

export default function App({ Component, pageProps }: AppProps) {
  return <Component {...pageProps} />;
}
