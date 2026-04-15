def eml(a, b)
  Math.exp(a) - Math.log(b)
end

nums = [[1.0, 0, "1", 1]]
seen = {1.0 => true}

5.times do |t|
  l = nums.size
  l.times do |i|
    l.times do |j|
      begin
        o = eml(nums[i][0], nums[j][0])
      rescue
        next
      end

      next if seen[o]
      seen[o] = true
      nums << [o, t, "eml(#{nums[i][2]},#{nums[j][2]})", [nums[i][3], nums[j][3]]]
    end
  end
end

puts nums.size

digits = []
nums.sort_by{|a|[a[0].nan? ? Float::INFINITY : a[0], *a[1..-1]]}.each do |vals|
  #digits << [k.to_i, v]
  a = vals * 1
  a[3] = a[3].inspect
  puts a * " "
end

m = {}
nums.each do |vals|
  v = vals[0]
  if m[v]
    if m[v][1] > vals[1]
      m[v] = vals
    end
  else
    m[v] = vals
  end
end

$lines = []
$expr_to_idx = {}

def emit(r)
  if $expr_to_idx[r]
    $expr_to_idx[r]
  else
    if r == 1
      return nil
    else
      a = emit(r[0])
      b = emit(r[1])
      idx = $lines.size

      a = idx if !a
      b = idx if !b

      $expr_to_idx[r] = idx
      $lines << "#{a} #{b}"
      return idx
    end
  end
end

def output(idx)
  $lines << "0 #{idx}"
end

v5_5749 = m[5.57494152476088][3]
emit(v5_5749)
v7_1011 = m[7.101145805871234][3]
emit(v7_1011)

v256_633 = [v5_5749, [v7_1011, 1]]
emit(v256_633)

e256_633 = [v256_633, 1]
emit(e256_633)

l_72 = m[4.279306225756326][3]
emit(l_72)

o_h = emit([l_72, e256_633])

l_108 = m[4.6833277863428036][3]
emit(l_108)

# TODO: e

o_l = emit([l_108, e256_633])

# TODO: o

l_44 = m[3.7842949574445384][3]

o_comma = emit([l_44, e256_633])

l_32 = m[3.463603562386439][3]

o_space = emit([l_32, e256_633])

# TODO: w
# TODO: o

# TODO: r

# TODO: d

l_33 = m[3.4976948922045583][3]
o_ex = emit([l_33, e256_633])

l_10 = m[2.3124493853003587][3]
o_ret = emit([l_10, e256_633])

inf = [e256_633, 1]

output(o_h)
output(o_l)
output(o_l)
output(o_comma)
output(o_space)
output(o_ex)
output(o_ret)

emit([inf, inf])

File.open("hello.eml", "w") do |of|
  $lines.each do |line|
    of.puts line
  end
end

puts "size: #{$lines.size}"