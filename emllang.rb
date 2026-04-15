#!/usr/bin/env ruby

prog = []
File.open(ARGV[0]).each_line do |line|
  line.sub!(/#.*/, '')
  line.strip!
  next if line.empty?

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

  if b < 0
    if !b.finite?
      c = STDIN.getc
      b = c ? c.ord : 0
    elsif b >= -256
      putc b
    end
  end

  if b >= 0
    mem[ip] = Math.exp(a) - Math.log(b)
    if ARGV[1] == "-d"
      STDERR.puts "ip=#{ip} eml(#{a}, #{b}) => #{mem[ip]}"
    end
  end

  if mem[ip].nan?
    break
  end

  ip = (ip + 1) % prog.size
end
