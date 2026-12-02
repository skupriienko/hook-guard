#![forbid(unsafe_code)]

use std::env;
use std::io::{self, BufRead, Read, Write};

use hook_guard_rs::{json_escape, pipe_guard};

fn extract_field(payload: &str, key: &str) -> Option<String> {
    let needle = format!("\"{key}\":");
    let idx = payload.find(&needle)?;
    let rest = payload[idx + needle.len()..].trim_start();
    if rest.starts_with("null") {
        return None;
    }
    if let Some(after_quote) = rest.strip_prefix('"') {
        if let Some(q_idx) = after_quote.find('"') {
            let candidate = &after_quote[..q_idx];
            if !candidate.contains('\\') {
                return Some(candidate.to_string());
            }
        }
        let mut out = String::new();
        let mut chars = after_quote.chars();
        while let Some(c) = chars.next() {
            if c == '\\' {
                match chars.next() {
                    Some('n') => out.push('\n'),
                    Some('r') => out.push('\r'),
                    Some('t') => out.push('\t'),
                    Some('"') => out.push('"'),
                    Some('\\') => out.push('\\'),
                    Some('/') => out.push('/'),
                    Some('b') => out.push('\u{0008}'),
                    Some('f') => out.push('\u{000c}'),
                    Some('u') => {
                        let hex: String = chars.by_ref().take(4).collect();
                        if hex.len() == 4 {
                            if let Ok(code) = u32::from_str_radix(&hex, 16) {
                                if let Some(ch) = char::from_u32(code) {
                                    out.push(ch);
                                }
                            }
                        }
                    }
                    Some(other) => out.push(other),
                    None => break,
                }
            } else if c == '"' {
                break;
            } else {
                out.push(c);
            }
        }
        return Some(out);
    }
    let end = rest
        .find(|c: char| c == ',' || c == '}' || c.is_whitespace())
        .unwrap_or(rest.len());
    Some(rest[..end].to_string())
}

fn handle_request(payload: &str) -> String {
    let op = extract_field(payload, "op").unwrap_or_default();
    if op == "pipe" {
        let text = extract_field(payload, "text").unwrap_or_default();
        let max_chars = extract_field(payload, "max_chars")
            .and_then(|v| v.parse::<usize>().ok())
            .unwrap_or(8000);
        let prefix = extract_field(payload, "critical_prefix").unwrap_or_default();
        let res = pipe_guard(&text, max_chars, &prefix);
        return format!(
            "{{\"ok\":true,\"text\":\"{}\",\"truncated\":{},\"original_length\":{},\"final_length\":{},\"digest\":\"{}\"}}",
            json_escape(&res.text),
            res.truncated,
            res.original_length,
            res.final_length,
            res.digest
        );
    }
    "{\"ok\":false,\"error\":\"unknown op\"}".to_string()
}

fn run_worker() -> io::Result<()> {
    let stdin = io::stdin();
    let stdout = io::stdout();
    let mut reader = io::BufReader::new(stdin.lock());
    let mut writer = io::BufWriter::new(stdout.lock());

    loop {
        let mut header = String::new();
        let n = reader.read_line(&mut header)?;
        if n == 0 {
            break;
        }
        let Ok(byte_len) = header.trim().parse::<usize>() else {
            let err = "{\"ok\":false,\"error\":\"invalid length header\"}";
            writeln!(writer, "{}\n{}", err.len(), err)?;
            writer.flush()?;
            continue;
        };
        let mut buf = vec![0u8; byte_len];
        reader.read_exact(&mut buf)?;
        let payload = String::from_utf8_lossy(&buf);
        let resp = handle_request(&payload);
        writeln!(writer, "{}\n{}", resp.len(), resp)?;
        writer.flush()?;
    }
    Ok(())
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.iter().any(|a| a == "--version") {
        println!("hook-guard-rs {}", env!("CARGO_PKG_VERSION"));
        return;
    }
    if args.iter().any(|a| a == "--worker") {
        if let Err(e) = run_worker() {
            eprintln!("worker error: {e}");
            std::process::exit(1);
        }
        return;
    }
    eprintln!("Usage: hook-guard-rs [--version | --worker]");
    std::process::exit(2);
}
