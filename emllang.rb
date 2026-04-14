#!/usr/bin/env ruby

def eml(a, b)
  if b < 0
    STDIN.getc.ord
  else
    Math.exp(a) - (b >= 0 ? Math.log(b) : STDIN.getc.ord)
  end
end

prog = []
File.open(ARGV[0]).each_line do |line|
  toks = line.split
  if toks.size != 2
    raise "Invalid number of inputs"
  end
  prog << [toks[0].to_i, toks[1].to_i]
end

mem = [1.0] * prog.size

ip = 0
while true
  a, b = prog[ip]
  if a < 0 || a >= prog.size
    raise "OOB read: #{a}"
  end
  if b < 0 || b >= prog.size
    raise "OOB read: #{b}"
  end

  a = mem[a]
  b = mem[b]

  mem[ip] = eml(a, b)

  STDERR.puts "eml(#{a}, #{b}) => #{mem[ip]}"

  if mem[ip].nan?
    break
  end

  ip = (ip + 1) % prog.size
end

mem.each do |v|
  break if v.nan?
  raise "Invalid output char #{v}" if v < 0 || v > 255
  putc v
end
