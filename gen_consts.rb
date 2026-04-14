def eml(a, b)
  Math.exp(a) - Math.log(b)
end

nums = [[1.0, "1.0"]]
seen = {1.0 => true}

4.times do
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
      nums << [o, "eml(#{nums[i][1]}, #{nums[j][1]})"]
    end
  end
end

p nums.size
#p nums

digits = []
nums.sort.each do |k, v|
  begin
    #digits << [k.to_i, v]
    puts "#{k} #{v}"
  rescue
  end
end
